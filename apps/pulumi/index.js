"use strict";

// Deploys apps/web (the frontend) to Firebase Hosting on an existing site.
//
// apps/web is a static export: `npm run build` writes dist/client (HTML, the
// hashed `/_next/static/` assets and public/). This program builds it locally,
// adds a runtime /app-config.json made from the auth and API stack outputs, and
// uploads the result through the Firebase Hosting REST API (deploy-hosting.mjs).
//
// Firebase was already added to the project and its default Hosting site exists,
// so no site resource is created here. Each change to the web sources, the
// runtime config or the deploy script creates a new Hosting version and release;
// earlier releases stay in Hosting's release history for rollback.

const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const command = require("@pulumi/command");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");

const config = new pulumi.Config();
// Optional: serve another API origin instead of the API stack's URL, e.g. the
// GKE copy's (infra/gke-apps). Remove it to serve the API stack's URL again.
const apiUrlOverride = config.get("apiUrlOverride");
if (apiUrlOverride !== undefined) {
    let parsed;
    try {
        parsed = new URL(apiUrlOverride);
    } catch {
        throw new pulumi.RunError(`apiUrlOverride must be an https:// origin, not ${JSON.stringify(apiUrlOverride)}.`);
    }
    if (parsed.protocol !== "https:" || parsed.pathname !== "/" || parsed.search || parsed.hash || parsed.username || parsed.password) {
        throw new pulumi.RunError(`apiUrlOverride must be an https:// origin with no path, not ${JSON.stringify(apiUrlOverride)}.`);
    }
}
// Fully qualified stack names, e.g. `organization/antagonist-auth/dev`.
const auth = new pulumi.StackReference(config.require("authStack"));
const api = new pulumi.StackReference(config.require("apiStack"));
// The project's default site has the project ID as its site ID.
const siteId = config.get("siteId") || project;
const webDir = path.resolve(__dirname, config.get("webDir") || path.join("..", "web"));
const distDir = path.join(webDir, "dist", "client");

const [nodeMajor, nodeMinor] = process.versions.node.split(".").map(Number);
if (nodeMajor < 22 || (nodeMajor === 22 && nodeMinor < 13)) {
    pulumi.log.warn(`apps/web requires Node.js 22.13+; this is ${process.version}, so the build may fail.`);
}

// ---- Source hash -------------------------------------------------------------
// Rebuild and redeploy only when the web sources change. Generated output,
// caches, installed packages and test artifacts (see apps/web/.gitignore and the
// repository .dockerignore) are skipped; they do not change what is built.
// Local .env files are hashed because Vite can embed their values in the build.
// Skipped at any depth.
const skippedDirs = new Set(["node_modules", "dist", "coverage", ".git"]);
// Skipped at the top of apps/web only, as in its .gitignore.
const skippedRootDirs = new Set([
    "out",
    ".next",
    ".vinext",
    ".wrangler",
    ".vercel",
    ".pnp",
    ".yarn",
    "test-results",
    "playwright-report",
    "outputs",
    "work",
]);
const skippedFiles = new Set([".DS_Store", "next-env.d.ts"]);
const skippedFile = (name) =>
    skippedFiles.has(name) || name.endsWith(".tsbuildinfo") || name.endsWith(".pem") || /-debug\.log/.test(name);
// Versioned screenshot baselines under tests/ (e.g. tests/e2e/snapshots) are
// skipped too: they are test references, not build inputs.
const skippedDir = (rel, name) =>
    skippedDirs.has(name) ||
    (rel === name && skippedRootDirs.has(name)) ||
    (rel.startsWith("tests/") && (name === "snapshots" || name === "__snapshots__"));

function listSources(dir, rel = "") {
    const files = [];
    const entries = fs.readdirSync(dir, { withFileTypes: true }).sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
    for (const entry of entries) {
        const relPath = rel ? `${rel}/${entry.name}` : entry.name;
        if (entry.isDirectory()) {
            if (!skippedDir(relPath, entry.name)) files.push(...listSources(path.join(dir, entry.name), relPath));
        } else if (entry.isFile() && !skippedFile(entry.name)) {
            files.push(relPath);
        }
    }
    return files;
}

function hashSources(root) {
    if (!fs.existsSync(path.join(root, "package-lock.json"))) {
        throw new pulumi.RunError(`${root} has no package-lock.json; set webDir to the apps/web directory.`);
    }
    const hash = crypto.createHash("sha256");
    // The lockfile is part of the walk; npm ci installs exactly what it records.
    for (const rel of listSources(root)) {
        const content = fs.readFileSync(path.join(root, rel));
        hash.update(`${rel}\0${content.length}\0`);
        hash.update(content);
    }
    return hash.digest("hex");
}

const sourceHash = hashSources(webDir);
const deployScript = path.join(__dirname, "deploy-hosting.mjs");
const deployScriptHash = crypto.createHash("sha256").update(fs.readFileSync(deployScript)).digest("hex");

// ---- Runtime config ------------------------------------------------------------
// Served as /app-config.json; the web app reads exactly this shape at startup.
// authDomain is the Hosting domain rather than <project>.firebaseapp.com, so the
// sign-in handler (/__/auth/handler, served by Firebase Hosting) is same-site and
// not blocked as third-party storage. All values are public: the API key only
// identifies the project to Firebase.
const firebaseConfig = auth.requireOutput("firebaseConfig");
const apiUrl = (apiUrlOverride ? pulumi.output(apiUrlOverride) : api.requireOutput("url"))
    .apply((url) => String(url).replace(/\/+$/, ""));
const appConfig = pulumi.all([firebaseConfig, apiUrl]).apply(([firebase, apiBaseUrl]) => ({
    apiBaseUrl,
    firebase: {
        apiKey: firebase.apiKey,
        authDomain: `${siteId}.web.app`,
        projectId: firebase.projectId,
        appId: firebase.appId,
    },
}));
const appConfigJson = appConfig.apply((value) => JSON.stringify(value));

// ---- Build -----------------------------------------------------------------------
// Runs on the machine running `pulumi up`. The same contract, formatting, lint,
// type, unit-test and production-build gate as CI must pass before uploading.
const build = new command.local.Command("build", {
    dir: webDir,
    create: "npm ci --no-audit --no-fund && npm run check",
    triggers: [sourceHash, "frontend-check-gate-1"],
});

// ---- Deploy ------------------------------------------------------------------------
// The access token comes from the provider's credentials (gcloud ADC) and is
// passed only through the environment; the script never prints it.
//
// The token is different on every run, which changes `environment`. A change
// that is only the token runs `update`, which re-prints the previous release
// (PULUMI_COMMAND_STDOUT) without deploying. Everything that changes what is
// served is in `triggers`, which replaces the command, so `create` runs again
// with a fresh token.
const accessToken = gcp.organizations.getClientConfigOutput().accessToken;

const deploy = new command.local.Command(
    "deploy",
    {
        dir: __dirname,
        create: "node deploy-hosting.mjs",
        update: "node deploy-hosting.mjs --keep-release",
        environment: {
            SITE_ID: siteId,
            PROJECT_ID: project,
            DIST_DIR: distDir,
            APP_CONFIG: appConfigJson,
            ACCESS_TOKEN: pulumi.secret(accessToken),
        },
        triggers: [sourceHash, appConfigJson, deployScriptHash, siteId, project, distDir],
    },
    { dependsOn: [build] },
);

// ---- Outputs -------------------------------------------------------------------------
exports.url = `https://${siteId}.web.app`;
exports.altUrl = `https://${siteId}.firebaseapp.com`;
exports.apiUrl = apiUrl;
exports.apiUrlSource = apiUrlOverride ? "apiUrlOverride" : "apiStack";
// Public runtime config, as served at /app-config.json. Not a secret, even if
// the auth stack marks the API key as one.
exports.appConfig = pulumi.unsecret(appConfig);
// The secret token makes every command output secret; the release name is not.
exports.release = pulumi.unsecret(deploy.stdout.apply((stdout) => stdout.trim()));

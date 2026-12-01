// Deploys a static directory to a Firebase Hosting site through the Hosting
// REST API (v1beta1), as `firebase deploy --only hosting` does:
//
//   1. create a version with the serving config (headers, clean URLs);
//   2. list every file's gzip hash (populateFiles) and upload only the hashes
//      Hosting doesn't already have;
//   3. finalize the version;
//   4. release it, which makes it live.
//
// Run by index.js (`pulumi up`); no npm dependencies. Prints only the release
// name on stdout; progress goes to stderr.
//
// Environment:
//   SITE_ID       Hosting site, e.g. the-antagonist-513806
//   PROJECT_ID    quota project, sent as x-goog-user-project
//   DIST_DIR      absolute path of the built site (apps/web/dist/client)
//   APP_CONFIG    JSON served as /app-config.json
//   ACCESS_TOKEN  OAuth access token with Firebase Hosting Admin; never printed
//   HOSTING_API_BASE  optional API base URL (default below), for testing
//
// `--keep-release` prints the previous release (PULUMI_COMMAND_STDOUT) instead
// of deploying; index.js runs it when only the access token changed.

import { createHash } from "node:crypto";
import { readdirSync, readFileSync, existsSync } from "node:fs";
import path from "node:path";
import { gzipSync } from "node:zlib";

const DEFAULT_API_BASE = "https://firebasehosting.googleapis.com/v1beta1";
const POPULATE_BATCH = 1000;
const UPLOAD_CONCURRENCY = 8;
const MAX_ATTEMPTS = 4;

// Mirrors apps/web/nginx.conf: hashed build assets are immutable for a year;
// everything else (HTML, /app-config.json, public/ files) is revalidated on
// every load. The two patterns don't overlap, so no rule depends on precedence.
// Paths starting with "_" outside /_next/static/ keep Hosting's default caching.
// nginx.conf sets no security headers, so none are added here.
const SERVING_CONFIG = {
    headers: [
        {
            glob: "/_next/static/**",
            headers: { "Cache-Control": "public, max-age=31536000, immutable" },
        },
        {
            regex: "^/(?:[^_].*)?$",
            headers: { "Cache-Control": "no-cache" },
        },
    ],
    // The export writes pages as <route>.html (vinext trailingSlash: false);
    // serve them without the extension and without a trailing slash.
    cleanUrls: true,
    trailingSlashBehavior: "REMOVE",
    // No rewrite to /index.html: the export has one route (/) and the app does
    // no client-side routing, so unknown paths get the exported 404.html.
};

class DeployError extends Error {}

function log(message) {
    process.stderr.write(`${message}\n`);
}

function requireEnv(name) {
    const value = process.env[name];
    if (!value) throw new DeployError(`${name} is not set.`);
    return value;
}

// ---- Files ---------------------------------------------------------------------
// Dotfiles and dot-directories (e.g. Vite's .vite/) are skipped, as the Firebase
// CLI's default ignore list does.
function walk(dir, rel = "") {
    const files = [];
    const entries = readdirSync(dir, { withFileTypes: true }).sort((a, b) =>
        a.name < b.name ? -1 : a.name > b.name ? 1 : 0,
    );
    for (const entry of entries) {
        if (entry.name.startsWith(".")) continue;
        const relPath = `${rel}/${entry.name}`;
        if (entry.isDirectory()) files.push(...walk(path.join(dir, entry.name), relPath));
        else if (entry.isFile()) files.push(relPath);
    }
    return files;
}

// Hosting stores files gzipped and addresses them by the SHA-256 of the gzip
// bytes. Node writes a zero mtime; the OS byte is fixed so hashes match across
// platforms.
function gzip(content) {
    const gz = gzipSync(content, { level: 9 });
    gz[9] = 3;
    return gz;
}

function collectFiles(distDir, appConfigJson) {
    if (!existsSync(path.join(distDir, "index.html"))) {
        throw new DeployError(`${distDir} has no index.html; build apps/web first.`);
    }
    const contents = new Map();
    for (const rel of walk(distDir)) contents.set(rel, readFileSync(path.join(distDir, ...rel.split("/").slice(1))));
    if (contents.has("/app-config.json")) log("Replacing the built /app-config.json with the generated one.");
    contents.set("/app-config.json", Buffer.from(`${JSON.stringify(appConfigJson, null, 2)}\n`));

    const files = {};
    const blobs = new Map();
    for (const [rel, content] of contents) {
        const gz = gzip(content);
        const hash = createHash("sha256").update(gz).digest("hex");
        files[rel] = hash;
        blobs.set(hash, gz);
    }
    return { files, blobs };
}

// ---- HTTP ------------------------------------------------------------------------
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const retryable = (status) => status === 429 || status >= 500;

async function request(method, url, { token, project, json, body, contentType }) {
    const headers = { Authorization: `Bearer ${token}`, "x-goog-user-project": project };
    if (json !== undefined) {
        headers["Content-Type"] = "application/json";
        body = JSON.stringify(json);
    } else if (contentType) {
        headers["Content-Type"] = contentType;
    }
    // Error messages carry the method, URL, status and response body only.
    const where = `${method} ${url}`;
    for (let attempt = 1; ; attempt++) {
        let response;
        try {
            response = await fetch(url, { method, headers, body });
        } catch (error) {
            if (attempt >= MAX_ATTEMPTS) throw new DeployError(`${where} failed: ${error.message}`);
            await sleep(1000 * 2 ** (attempt - 1));
            continue;
        }
        const text = await response.text();
        if (response.ok) return text ? JSON.parse(text) : {};
        if (retryable(response.status) && attempt < MAX_ATTEMPTS) {
            log(`${where}: HTTP ${response.status}, retrying`);
            await sleep(1000 * 2 ** (attempt - 1));
            continue;
        }
        throw new DeployError(`${where} failed: HTTP ${response.status}\n${text.slice(0, 4000)}`);
    }
}

async function mapLimit(items, limit, fn) {
    let next = 0;
    let failed = false;
    // After the first failure, workers stop taking new items.
    const worker = async () => {
        while (!failed && next < items.length) {
            try {
                await fn(items[next++]);
            } catch (error) {
                failed = true;
                throw error;
            }
        }
    };
    await Promise.all(Array.from({ length: Math.min(limit, items.length) }, worker));
}

// ---- Deploy ------------------------------------------------------------------------
async function deploy() {
    const site = requireEnv("SITE_ID");
    const project = requireEnv("PROJECT_ID");
    const distDir = path.resolve(requireEnv("DIST_DIR"));
    const token = requireEnv("ACCESS_TOKEN");
    let appConfig;
    try {
        appConfig = JSON.parse(requireEnv("APP_CONFIG"));
    } catch (error) {
        if (error instanceof DeployError) throw error;
        throw new DeployError(`APP_CONFIG is not valid JSON: ${error.message}`);
    }
    const base = (process.env.HOSTING_API_BASE || DEFAULT_API_BASE).replace(/\/+$/, "");
    const auth = { token, project };

    const { files, blobs } = collectFiles(distDir, appConfig);
    const paths = Object.keys(files);
    log(`Site ${site}: ${paths.length} files from ${distDir}`);

    const version = await request("POST", `${base}/sites/${site}/versions`, {
        ...auth,
        json: { config: SERVING_CONFIG },
    });
    const versionName = version.name;
    log(`Created ${versionName}`);

    try {
        const required = new Set();
        let uploadUrl;
        for (let i = 0; i < paths.length; i += POPULATE_BATCH) {
            const batch = Object.fromEntries(paths.slice(i, i + POPULATE_BATCH).map((p) => [p, files[p]]));
            const populated = await request("POST", `${base}/${versionName}:populateFiles`, {
                ...auth,
                json: { files: batch },
            });
            for (const hash of populated.uploadRequiredHashes || []) required.add(hash);
            uploadUrl = populated.uploadUrl || uploadUrl;
        }

        const hashes = [...required];
        if (hashes.length && !uploadUrl) throw new DeployError("populateFiles returned hashes to upload but no uploadUrl.");
        log(`Uploading ${hashes.length} of ${blobs.size} unique files`);
        await mapLimit(hashes, UPLOAD_CONCURRENCY, async (hash) => {
            const blob = blobs.get(hash);
            if (!blob) throw new DeployError(`populateFiles asked for unknown hash ${hash}.`);
            await request("POST", `${uploadUrl}/${hash}`, {
                ...auth,
                body: blob,
                contentType: "application/octet-stream",
            });
        });

        await request("PATCH", `${base}/${versionName}?update_mask=status`, {
            ...auth,
            json: { status: "FINALIZED" },
        });
        log(`Finalized ${versionName}`);
    } catch (error) {
        // Leave no half-populated version behind; Hosting deletes abandoned ones.
        await request("PATCH", `${base}/${versionName}?update_mask=status`, {
            ...auth,
            json: { status: "ABANDONED" },
        }).catch(() => log(`Could not abandon ${versionName}.`));
        throw error;
    }

    const release = await request(
        "POST",
        `${base}/sites/${site}/releases?versionName=${encodeURIComponent(versionName)}`,
        { ...auth, json: { message: "Deployed by the antagonist-web Pulumi stack" } },
    );
    log(`Released ${release.name}: https://${site}.web.app`);
    process.stdout.write(`${release.name}\n`);
}

async function main() {
    const previous = (process.env.PULUMI_COMMAND_STDOUT || "").trim();
    if (process.argv.includes("--keep-release") && previous) {
        log(`Site content unchanged; keeping ${previous}`);
        process.stdout.write(`${previous}\n`);
        return;
    }
    await deploy();
}

main().catch((error) => {
    log(error instanceof DeployError ? error.message : error.stack || String(error));
    // Let pending HTTP handles and diagnostic output close normally. Forcing
    // exit here crashes native Windows Node 24.3.0 during failed-upload cleanup.
    process.exitCode = 1;
});

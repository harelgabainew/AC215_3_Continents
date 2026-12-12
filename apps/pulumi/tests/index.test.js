"use strict";

const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFile } = require("node:child_process");
const test = require("node:test");

const runner = path.join(__dirname, "helpers", "run-program.js");
const programDir = path.resolve(__dirname, "..");
const stackOutputs = {
    "org/antagonist-auth/dev": { firebaseConfig: { apiKey: "key-1", authDomain: "ignored.firebaseapp.com", projectId: "test-project", appId: "app-1" } },
    "org/antagonist-api/dev": { url: "https://api.example.run.app/" },
};
const baseConfig = {
    "gcp:project": "test-project",
    "antagonist-web:authStack": "org/antagonist-auth/dev",
    "antagonist-web:apiStack": "org/antagonist-api/dev",
};
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "antagonist-web-pulumi-"));
test.after(() => fs.rmSync(scratch, { recursive: true, force: true }));

// A throwaway stand-in for apps/web. Its `check` script would create `marker`
// if `npm run check` ever ran, which proves (by absence) that mocks stop the
// Command provider. Its lockfile is valid, so a real `npm ci` would succeed.
function makeWeb(name, extra = {}) {
    const dir = path.join(scratch, name);
    const marker = path.join(scratch, `${name}.marker`);
    const files = {
        "package.json": JSON.stringify({ name: "fixture", version: "1.0.0", scripts: { check: `node -e "require('fs').writeFileSync(${JSON.stringify(marker)}, 'ran')"` } }),
        "package-lock.json": JSON.stringify({ name: "fixture", version: "1.0.0", lockfileVersion: 3, requires: true, packages: { "": { name: "fixture", version: "1.0.0" } } }),
        "app/page.tsx": "export default 1;\n",
        ...extra,
    };
    for (const [rel, content] of Object.entries(files)) {
        fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true });
        fs.writeFileSync(path.join(dir, rel), content);
    }
    return { dir, marker };
}

function run(config, { stacks = stackOutputs, env = {} } = {}) {
    const resultFile = path.join(scratch, `result-${crypto.randomUUID()}.json`);
    return new Promise((resolve, reject) => {
        execFile(process.execPath, [runner], {
            cwd: programDir,
            // No inherited environment: no cloud credentials can leak in.
            env: { PATH: process.env.PATH, HOME: scratch, TEST_CONFIG: JSON.stringify(config), TEST_STACKS: JSON.stringify(stacks), RESULT_FILE: resultFile, ...env },
            timeout: 25000,
        }, (error, _stdout, stderr) => {
            // A program that throws before registering leaves Pulumi's promise-leak
            // detector to exit non-zero; the harness still wrote its result.
            if (error && !fs.existsSync(resultFile)) return reject(new Error(`${error.message}\n${stderr}`));
            const result = JSON.parse(fs.readFileSync(resultFile, "utf8"));
            result.byName = (name) => result.registrations.find((item) => item.name === name);
            resolve(result);
        });
    });
}

const sourceHash = (root, entries) => {
    const hash = crypto.createHash("sha256");
    for (const [rel, content] of entries) {
        const buffer = Buffer.from(content);
        hash.update(`${rel}\0${buffer.length}\0`);
        hash.update(buffer);
    }
    return hash.digest("hex");
};

test("mocks keep command.local from executing anything", async () => {
    const web = makeWeb("no-exec");
    const result = await run({ ...baseConfig, "antagonist-web:webDir": web.dir });
    assert.equal(result.error, undefined);
    const build = result.byName("build");
    const deploy = result.byName("deploy");
    // The resources were registered (intercepted by the mock monitor) ...
    assert.equal(build.type, "command:local:Command");
    assert.equal(deploy.type, "command:local:Command");
    assert.equal(build.inputs.dir, web.dir);
    // ... but the commands never ran: no marker from `npm run check` (the
    // fixture's check script writes it, verified by hand), nothing built.
    assert.equal(fs.existsSync(web.marker), false);
    assert.equal(fs.existsSync(path.join(web.dir, "dist")), false);
    // The stdout the program sees is the mock's, not a real command's.
    assert.equal(result.outputs.release, "sites/test/releases/mock-release");
});

test("build and deploy commands, ordering and secret token handling", async () => {
    const web = makeWeb("commands");
    const result = await run({ ...baseConfig, "antagonist-web:webDir": web.dir });
    const build = result.byName("build").inputs;
    const deploy = result.byName("deploy").inputs;
    assert.equal(build.create, "npm ci --no-audit --no-fund && npm run check");
    assert.equal(build.update, undefined);
    assert.equal(deploy.create, "node deploy-hosting.mjs");
    assert.equal(deploy.update, "node deploy-hosting.mjs --keep-release");
    assert.equal(deploy.dir, programDir);
    assert.ok(fs.existsSync(path.join(deploy.dir, "deploy-hosting.mjs")));
    assert.equal(deploy.environment.SITE_ID, "test-project");
    assert.equal(deploy.environment.PROJECT_ID, "test-project");
    assert.equal(deploy.environment.DIST_DIR, path.join(web.dir, "dist", "client"));
    assert.equal(deploy.environment.ACCESS_TOKEN, "mock-access-token");
    assert.equal(JSON.parse(deploy.environment.APP_CONFIG).apiBaseUrl, "https://api.example.run.app");
    // The environment (which carries the token) is a secret input; the build's is not.
    assert.deepEqual(result.byName("deploy").secrets, ["environment"]);
    assert.deepEqual(result.byName("build").secrets, []);
    const order = result.registrations.filter((item) => item.type === "command:local:Command").map((item) => item.name);
    assert.deepEqual(order, ["build", "deploy"]);
    // The access token is only ever in the environment, never in a trigger.
    for (const trigger of deploy.triggers) assert.ok(!String(trigger).includes("mock-access-token"));
    assert.ok(!JSON.stringify(build).includes("mock-access-token"));
});

test("app-config shape: web.app authDomain, API url without trailing slash", async () => {
    const web = makeWeb("app-config");
    const result = await run({ ...baseConfig, "antagonist-web:siteId": "my-site", "antagonist-web:webDir": web.dir },
        { stacks: { ...stackOutputs, "org/antagonist-api/dev": { url: "https://api.example.run.app///" } } });
    const expected = {
        apiBaseUrl: "https://api.example.run.app",
        firebase: { apiKey: "key-1", authDomain: "my-site.web.app", projectId: "test-project", appId: "app-1" },
    };
    assert.deepEqual(result.outputs.appConfig, expected);
    assert.deepEqual(Object.keys(result.outputs.appConfig.firebase), ["apiKey", "authDomain", "projectId", "appId"]);
    assert.equal(result.outputs.apiUrl, "https://api.example.run.app");
    assert.deepEqual(JSON.parse(result.byName("deploy").inputs.environment.APP_CONFIG), expected);
    // authDomain comes from the Hosting site, not from the auth stack's value.
    assert.ok(!JSON.stringify(result.outputs.appConfig).includes("firebaseapp.com"));
});

test("site id defaults to the project and drives the URLs", async () => {
    const web = makeWeb("site-default");
    const result = await run({ ...baseConfig, "antagonist-web:webDir": web.dir });
    assert.equal(result.outputs.url, "https://test-project.web.app");
    assert.equal(result.outputs.altUrl, "https://test-project.firebaseapp.com");
    assert.equal(result.outputs.appConfig.firebase.authDomain, "test-project.web.app");
    assert.equal(result.byName("deploy").inputs.environment.SITE_ID, "test-project");
    const custom = await run({ ...baseConfig, "antagonist-web:siteId": "custom-site", "antagonist-web:webDir": web.dir });
    assert.equal(custom.outputs.url, "https://custom-site.web.app");
    assert.equal(custom.outputs.altUrl, "https://custom-site.firebaseapp.com");
    assert.equal(custom.byName("deploy").inputs.environment.SITE_ID, "custom-site");
    assert.equal(custom.byName("deploy").inputs.environment.PROJECT_ID, "test-project");
});

test("stack references use the configured fully qualified names", async () => {
    const web = makeWeb("stackrefs");
    const result = await run({ ...baseConfig, "antagonist-web:webDir": web.dir });
    const refs = result.registrations.filter((item) => item.type === "pulumi:pulumi:StackReference").map((item) => item.inputs.name).sort();
    assert.deepEqual(refs, ["org/antagonist-api/dev", "org/antagonist-auth/dev"]);
    // Only Commands, StackReferences and the provider-less invoke: nothing else is created.
    const types = new Set(result.registrations.map((item) => item.type));
    assert.deepEqual([...types].sort(), ["command:local:Command", "pulumi:pulumi:StackReference"]);
});

test("triggers: rebuild and redeploy only on what changes the served site", async () => {
    const web = makeWeb("triggers");
    const config = { ...baseConfig, "antagonist-web:webDir": web.dir };
    const first = await run(config);
    const build = first.byName("build").inputs;
    const deploy = first.byName("deploy").inputs;
    const deployScriptHash = crypto.createHash("sha256").update(fs.readFileSync(path.join(programDir, "deploy-hosting.mjs"))).digest("hex");
    const expectedHash = sourceHash(web.dir, [
        ["app/page.tsx", "export default 1;\n"],
        ["package-lock.json", fs.readFileSync(path.join(web.dir, "package-lock.json"), "utf8")],
        ["package.json", fs.readFileSync(path.join(web.dir, "package.json"), "utf8")],
    ]);
    assert.match(build.triggers[0], /^[0-9a-f]{64}$/);
    assert.equal(build.triggers[0], expectedHash);
    assert.deepEqual(build.triggers, [expectedHash, "frontend-check-gate-1"]);
    // The access token is deliberately not a trigger; everything served is.
    assert.deepEqual(deploy.triggers, [expectedHash, JSON.stringify(first.outputs.appConfig), deployScriptHash, "test-project", "test-project", path.join(web.dir, "dist", "client")]);

    // Skipped paths do not change the hash.
    for (const rel of ["node_modules/pkg/index.js", "dist/client/index.html", "coverage/lcov.info", ".git/HEAD", "out/x.html", ".next/cache", "tsconfig.tsbuildinfo",
        ".DS_Store", "next-env.d.ts", "key.pem", "npm-debug.log", "tests/e2e/snapshots/a.png", "tests/__snapshots__/b.snap", "test-results/r.json", "playwright-report/i.html"]) {
        fs.mkdirSync(path.dirname(path.join(web.dir, rel)), { recursive: true });
        fs.writeFileSync(path.join(web.dir, rel), `ignored ${rel}`);
    }
    const ignored = await run(config);
    assert.equal(ignored.byName("build").inputs.triggers[0], expectedHash);
    assert.deepEqual(ignored.byName("deploy").inputs.triggers, deploy.triggers);

    // Included changes do: a source edit, a nested `out/` dir, and a local .env.
    for (const [rel, content] of [["app/page.tsx", "export default 2;\n"], ["lib/out/keep.ts", "x"], [".env.local", "VITE_X=1"]]) {
        const before = (await run(config)).byName("build").inputs.triggers[0];
        fs.mkdirSync(path.dirname(path.join(web.dir, rel)), { recursive: true });
        fs.writeFileSync(path.join(web.dir, rel), content);
        const after = await run(config);
        assert.notEqual(after.byName("build").inputs.triggers[0], before, rel);
        assert.equal(after.byName("deploy").inputs.triggers[0], after.byName("build").inputs.triggers[0]);
    }
});

test("runtime config, site and project changes retrigger the deploy but not the build", async () => {
    const web = makeWeb("deploy-triggers");
    const config = { ...baseConfig, "antagonist-web:webDir": web.dir };
    const base = await run(config);
    const apiChanged = await run(config, { stacks: { ...stackOutputs, "org/antagonist-api/dev": { url: "https://other.run.app" } } });
    const siteChanged = await run({ ...config, "antagonist-web:siteId": "other-site" });
    for (const changed of [apiChanged, siteChanged]) {
        assert.deepEqual(changed.byName("build").inputs.triggers, base.byName("build").inputs.triggers);
        assert.notDeepEqual(changed.byName("deploy").inputs.triggers, base.byName("deploy").inputs.triggers);
    }
    // A trailing-slash-only difference in the API url is not a change.
    const slash = await run(config, { stacks: { ...stackOutputs, "org/antagonist-api/dev": { url: "https://api.example.run.app" } } });
    assert.deepEqual(slash.byName("deploy").inputs.triggers, base.byName("deploy").inputs.triggers);
});

test("configuration errors fail before any resource is created", async () => {
    const web = makeWeb("errors");
    const noProject = { ...baseConfig, "antagonist-web:webDir": web.dir };
    delete noProject["gcp:project"];
    assert.match((await run(noProject)).error, /project/);
    const noAuth = { ...baseConfig, "antagonist-web:webDir": web.dir };
    delete noAuth["antagonist-web:authStack"];
    const missingAuth = await run(noAuth);
    assert.match(missingAuth.error, /authStack/);
    assert.equal(missingAuth.registrations.length, 0);
    const noApi = { ...baseConfig, "antagonist-web:webDir": web.dir };
    delete noApi["antagonist-web:apiStack"];
    assert.match((await run(noApi)).error, /apiStack/);
    const empty = path.join(scratch, "empty-web");
    fs.mkdirSync(empty);
    const missingLock = await run({ ...baseConfig, "antagonist-web:webDir": empty });
    assert.match(missingLock.error, /no package-lock\.json/);
    assert.equal(missingLock.registrations.filter((item) => item.type === "command:local:Command").length, 0);
});

test("apiUrlOverride replaces the API stack's url in app-config, redeploying without a rebuild", async () => {
    const web = makeWeb("override");
    const config = { ...baseConfig, "antagonist-web:webDir": web.dir };
    const base = await run(config);
    assert.equal(base.outputs.apiUrlSource, "apiStack");
    const result = await run({ ...config, "antagonist-web:apiUrlOverride": "https://gke.example.cloud.goog/" });
    assert.equal(result.error, undefined);
    assert.equal(result.outputs.apiUrl, "https://gke.example.cloud.goog");
    assert.equal(result.outputs.apiUrlSource, "apiUrlOverride");
    assert.equal(result.outputs.appConfig.apiBaseUrl, "https://gke.example.cloud.goog");
    assert.equal(JSON.parse(result.byName("deploy").inputs.environment.APP_CONFIG).apiBaseUrl, "https://gke.example.cloud.goog");
    assert.deepEqual(result.outputs.appConfig.firebase, base.outputs.appConfig.firebase);
    assert.deepEqual(result.byName("build").inputs.triggers, base.byName("build").inputs.triggers);
    assert.notDeepEqual(result.byName("deploy").inputs.triggers, base.byName("deploy").inputs.triggers);
});

test("an apiUrlOverride that is not an https origin fails before any resource is created", async () => {
    const web = makeWeb("override-errors");
    for (const value of ["http://gke.example.cloud.goog", "https://gke.example.cloud.goog/api", "https://gke.example.cloud.goog/?a=1", "gke.example.cloud.goog", ""]) {
        const result = await run({ ...baseConfig, "antagonist-web:webDir": web.dir, "antagonist-web:apiUrlOverride": value });
        assert.match(result.error || "", /apiUrlOverride must be an https:\/\/ origin/, value);
        assert.equal(result.registrations.length, 0, value);
    }
});

test("old Node.js versions only warn", async () => {
    const web = makeWeb("node-version");
    const config = { ...baseConfig, "antagonist-web:webDir": web.dir };
    const old = await run(config, { env: { TEST_NODE_VERSION: "22.12.0" } });
    assert.equal(old.error, undefined);
    assert.equal(old.warnings.length, 1);
    assert.match(old.warnings[0], /22\.13\+/);
    for (const version of ["22.13.0", "24.0.1"]) assert.deepEqual((await run(config, { env: { TEST_NODE_VERSION: version } })).warnings, []);
    assert.equal((await run(config, { env: { TEST_NODE_VERSION: "20.19.0" } })).warnings.length, 1);
});

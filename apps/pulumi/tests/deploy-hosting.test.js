"use strict";

// deploy-hosting.mjs runs main() when imported, so it cannot be imported for its
// helpers (walk, gzip, collectFiles, requireEnv) without deploying. These tests
// run it as a child process with a scrubbed environment against a fake Hosting
// API on 127.0.0.1 (HOSTING_API_BASE), so they exercise those helpers end to end
// with no network access, no credentials and no production code changes.
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const http = require("node:http");
const os = require("node:os");
const path = require("node:path");
const zlib = require("node:zlib");
const { execFile } = require("node:child_process");
const test = require("node:test");

const script = path.resolve(__dirname, "..", "deploy-hosting.mjs");
const TOKEN = "super-secret-token-value";
const scratch = fs.mkdtempSync(path.join(os.tmpdir(), "antagonist-deploy-hosting-"));
test.after(() => fs.rmSync(scratch, { recursive: true, force: true }));

function makeDist(name, files) {
    const dir = path.join(scratch, name);
    for (const [rel, content] of Object.entries(files)) {
        fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true });
        fs.writeFileSync(path.join(dir, rel), content);
    }
    return dir;
}

// Same recipe the script documents: gzip level 9, OS byte fixed to 3, SHA-256 of the gzip bytes.
function expectedGzip(content) {
    const gz = zlib.gzipSync(content, { level: 9 });
    gz[9] = 3;
    return { gz, hash: crypto.createHash("sha256").update(gz).digest("hex") };
}

// A fake Firebase Hosting API. `behavior` can override responses per call.
async function startServer(behavior = {}) {
    const calls = [];
    const server = http.createServer((req, res) => {
        const chunks = [];
        req.on("data", (chunk) => chunks.push(chunk));
        req.on("end", () => {
            const body = Buffer.concat(chunks);
            const call = { method: req.method, url: req.url, headers: req.headers, body };
            if (req.headers["content-type"] === "application/json" && body.length) call.json = JSON.parse(body.toString());
            calls.push(call);
            const override = behavior.respond && behavior.respond(call, calls);
            const send = (status, payload) => {
                res.writeHead(status, { "Content-Type": "application/json" });
                res.end(payload === undefined ? "" : JSON.stringify(payload));
            };
            if (override) return send(override.status, override.body);
            const base = `http://127.0.0.1:${server.address().port}`;
            if (req.method === "POST" && /^\/sites\/[^/]+\/versions$/.test(req.url)) return send(200, { name: "sites/test-site/versions/v1" });
            if (req.url.endsWith(":populateFiles")) {
                const hashes = Object.values(call.json.files);
                return send(200, { uploadRequiredHashes: behavior.required ? behavior.required(hashes) : hashes, uploadUrl: `${base}/upload/v1` });
            }
            if (req.url.startsWith("/upload/v1/")) return send(200, {});
            if (req.method === "PATCH") return send(200, { name: "sites/test-site/versions/v1", status: call.json.status });
            if (req.method === "POST" && req.url.startsWith("/sites/test-site/releases")) return send(200, { name: "sites/test-site/releases/r1" });
            return send(404, { error: "unexpected" });
        });
    });
    await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
    return { calls, base: `http://127.0.0.1:${server.address().port}/`, close: () => new Promise((resolve) => server.close(resolve)) };
}

function run(args, env) {
    return new Promise((resolve) => {
        // Scrubbed environment: nothing from the developer's shell (gcloud, tokens, proxies).
        execFile(process.execPath, [script, ...args], { env: { PATH: process.env.PATH, HOME: scratch, ...env }, timeout: 25000, encoding: "utf8" },
            (error, stdout, stderr) => resolve({ code: error ? error.code : 0, stdout, stderr }));
    });
}

const appConfig = { apiBaseUrl: "https://api.example.run.app", firebase: { apiKey: "k", authDomain: "test-site.web.app", projectId: "test-project", appId: "a" } };
const deployEnv = (dist, base, extra = {}) => ({ SITE_ID: "test-site", PROJECT_ID: "test-project", DIST_DIR: dist, ACCESS_TOKEN: TOKEN, APP_CONFIG: JSON.stringify(appConfig), HOSTING_API_BASE: base, ...extra });

test("requireEnv: every required variable fails closed before any request", async () => {
    const server = await startServer();
    const dist = makeDist("env", { "index.html": "<html></html>" });
    const full = deployEnv(dist, server.base);
    for (const name of ["SITE_ID", "PROJECT_ID", "DIST_DIR", "ACCESS_TOKEN", "APP_CONFIG"]) {
        const env = { ...full };
        delete env[name];
        const result = await run([], env);
        assert.equal(result.code, 1, name);
        assert.equal(result.stderr.trim(), `${name} is not set.`);
        assert.equal(result.stdout, "");
        // An empty value is as bad as a missing one.
        assert.equal((await run([], { ...full, [name]: "" })).stderr.trim(), `${name} is not set.`);
    }
    const badJson = await run([], { ...full, APP_CONFIG: "{not json" });
    assert.equal(badJson.code, 1);
    assert.match(badJson.stderr, /^APP_CONFIG is not valid JSON/);
    assert.equal(server.calls.length, 0);
    await server.close();
});

test("--keep-release prints the previous release without touching the API", async () => {
    const server = await startServer();
    const env = { HOSTING_API_BASE: server.base, PULUMI_COMMAND_STDOUT: "  sites/test-site/releases/prev\n" };
    const kept = await run(["--keep-release"], env);
    assert.equal(kept.code, 0);
    assert.equal(kept.stdout, "sites/test-site/releases/prev\n");
    assert.match(kept.stderr, /keeping sites\/test-site\/releases\/prev/);
    // Without a previous release (or without the flag) it falls through to a deploy, which needs its env.
    assert.match((await run(["--keep-release"], { HOSTING_API_BASE: server.base })).stderr, /SITE_ID is not set/);
    assert.match((await run([], env)).stderr, /SITE_ID is not set/);
    assert.equal(server.calls.length, 0);
    await server.close();
});

test("a dist directory without index.html is rejected before any request", async () => {
    const server = await startServer();
    const dist = makeDist("no-index", { "about.html": "x" });
    const result = await run([], deployEnv(dist, server.base));
    assert.equal(result.code, 1);
    assert.match(result.stderr, /has no index\.html; build apps\/web first\./);
    assert.equal(server.calls.length, 0);
    await server.close();
});

test("deploys the walked, gzipped, content-addressed files in the documented order", async () => {
    const server = await startServer();
    const files = {
        "index.html": "<html>home</html>",
        "404.html": "<html>missing</html>",
        "_next/static/chunks/app.js": "console.log('app');",
        "_next/static/css/site.css": "body{}",
        "nested/deep/page.html": "<html>deep</html>",
        "copy-a.txt": "identical",
        "copy-b.txt": "identical",
        "app-config.json": '{"built":"placeholder, replaced by the generated one"}',
        ".vite/manifest.json": "{}",
        ".hidden": "dotfile",
        "nested/.also-hidden/x.txt": "dot directory",
    };
    const dist = makeDist("deploy", files);
    const result = await run([], deployEnv(dist, server.base));
    assert.equal(result.code, 0, result.stderr);

    // stdout is only the release name; progress is on stderr; the token appears nowhere.
    assert.equal(result.stdout, "sites/test-site/releases/r1\n");
    assert.match(result.stderr, /Replacing the built \/app-config\.json with the generated one\./);
    assert.match(result.stderr, /Site test-site: 8 files from /);
    assert.ok(!result.stdout.includes(TOKEN) && !result.stderr.includes(TOKEN));

    // Request sequence: create version, populate, one upload per unique blob, finalize, release.
    const summary = server.calls.map((call) => `${call.method} ${call.url.split("?")[0]}`);
    assert.equal(summary[0], "POST /sites/test-site/versions");
    assert.equal(summary[1], "POST /sites/test-site/versions/v1:populateFiles");
    assert.equal(summary.at(-2), "PATCH /sites/test-site/versions/v1");
    assert.equal(summary.at(-1), "POST /sites/test-site/releases");
    assert.equal(server.calls.at(-2).url, "/sites/test-site/versions/v1?update_mask=status");
    assert.deepEqual(server.calls.at(-2).json, { status: "FINALIZED" });
    assert.equal(server.calls.at(-1).url, "/sites/test-site/releases?versionName=sites%2Ftest-site%2Fversions%2Fv1");
    for (const call of server.calls) {
        assert.equal(call.headers.authorization, `Bearer ${TOKEN}`);
        assert.equal(call.headers["x-goog-user-project"], "test-project");
    }

    // Serving config: immutable build assets, everything else revalidated, clean URLs.
    const { config } = server.calls[0].json;
    assert.deepEqual(config.headers[0], { glob: "/_next/static/**", headers: { "Cache-Control": "public, max-age=31536000, immutable" } });
    assert.equal(config.headers[1].headers["Cache-Control"], "no-cache");
    const noCache = new RegExp(config.headers[1].regex);
    assert.ok(noCache.test("/") && noCache.test("/index.html") && noCache.test("/app-config.json"));
    assert.ok(!noCache.test("/_next/static/chunks/app.js"));
    assert.equal(config.cleanUrls, true);
    assert.equal(config.trailingSlashBehavior, "REMOVE");
    assert.equal(config.rewrites, undefined);

    // Walked files: leading slash, sorted, dotfiles and dot directories skipped.
    const generatedConfig = `${JSON.stringify(appConfig, null, 2)}\n`;
    const expected = { ...files, "app-config.json": generatedConfig };
    for (const rel of [".vite/manifest.json", ".hidden", "nested/.also-hidden/x.txt"]) delete expected[rel];
    const populated = server.calls[1].json.files;
    assert.deepEqual(Object.keys(populated).sort(), Object.keys(expected).map((rel) => `/${rel}`).sort());
    for (const [rel, content] of Object.entries(expected)) assert.equal(populated[`/${rel}`], expectedGzip(Buffer.from(content)).hash, rel);

    // Uploads: only unique hashes, each body is the gzip whose SHA-256 is its address.
    const uploads = server.calls.filter((call) => call.url.startsWith("/upload/v1/"));
    const uniqueHashes = new Set(Object.values(populated));
    assert.equal(uniqueHashes.size, 7);
    assert.equal(uploads.length, uniqueHashes.size);
    assert.match(result.stderr, /Uploading 7 of 7 unique files/);
    for (const upload of uploads) {
        const hash = upload.url.split("/").pop();
        assert.equal(upload.headers["content-type"], "application/octet-stream");
        assert.equal(crypto.createHash("sha256").update(upload.body).digest("hex"), hash);
        assert.equal(upload.body[9], 3);
    }
    const byHash = new Map(uploads.map((upload) => [upload.url.split("/").pop(), upload.body]));
    assert.equal(zlib.gunzipSync(byHash.get(populated["/app-config.json"])).toString(), generatedConfig);
    assert.equal(zlib.gunzipSync(byHash.get(populated["/index.html"])).toString(), "<html>home</html>");
    assert.equal(populated["/copy-a.txt"], populated["/copy-b.txt"]);
    await server.close();
});

test("only hashes Hosting asks for are uploaded", async () => {
    const dist = makeDist("partial", { "index.html": "<html>one</html>", "a.txt": "already on hosting", "b.txt": "new" });
    const already = expectedGzip(Buffer.from("already on hosting")).hash;
    const server = await startServer({ required: (hashes) => hashes.filter((hash) => hash !== already) });
    const result = await run([], deployEnv(dist, server.base));
    assert.equal(result.code, 0, result.stderr);
    const uploaded = server.calls.filter((call) => call.url.startsWith("/upload/v1/")).map((call) => call.url.split("/").pop());
    assert.equal(uploaded.length, 3);
    assert.ok(!uploaded.includes(already));
    assert.match(result.stderr, /Uploading 3 of 4 unique files/);
    await server.close();
});

test("more than 1000 files are populated in batches", async () => {
    const files = { "index.html": "<html></html>" };
    for (let i = 0; i < 1000; i++) files[`pages/p${String(i).padStart(4, "0")}.html`] = `page ${i}`;
    const dist = makeDist("many", files);
    const server = await startServer({ required: () => [] });
    const result = await run([], deployEnv(dist, server.base));
    assert.equal(result.code, 0, result.stderr);
    const populates = server.calls.filter((call) => call.url.endsWith(":populateFiles"));
    assert.deepEqual(populates.map((call) => Object.keys(call.json.files).length), [1000, 2]);
    assert.equal(server.calls.filter((call) => call.url.startsWith("/upload/v1/")).length, 0);
    await server.close();
});

test("a failed upload abandons the version and releases nothing", async () => {
    const dist = makeDist("upload-fails", { "index.html": "<html></html>" });
    const server = await startServer({ respond: (call) => (call.url.startsWith("/upload/v1/") ? { status: 400, body: { error: "bad blob" } } : undefined) });
    const result = await run([], deployEnv(dist, server.base));
    assert.equal(result.code, 1);
    assert.match(result.stderr, /POST http:\/\/127\.0\.0\.1:\d+\/upload\/v1\/[0-9a-f]{64} failed: HTTP 400/);
    assert.ok(!result.stderr.includes(TOKEN));
    assert.equal(result.stdout, "");
    const patches = server.calls.filter((call) => call.method === "PATCH");
    assert.deepEqual(patches.map((call) => call.json), [{ status: "ABANDONED" }]);
    assert.ok(!server.calls.some((call) => call.url.startsWith("/sites/test-site/releases")));
    await server.close();
});

test("populateFiles hashes without an uploadUrl, or unknown hashes, are errors", async () => {
    const dist = makeDist("bad-populate", { "index.html": "<html></html>" });
    const noUrl = await startServer({ respond: (call) => (call.url.endsWith(":populateFiles") ? { status: 200, body: { uploadRequiredHashes: ["a".repeat(64)] } } : undefined) });
    const first = await run([], deployEnv(dist, noUrl.base));
    assert.equal(first.code, 1);
    assert.match(first.stderr, /no uploadUrl/);
    assert.deepEqual(noUrl.calls.filter((call) => call.method === "PATCH").map((call) => call.json.status), ["ABANDONED"]);
    await noUrl.close();
    const unknown = await startServer({ required: () => ["f".repeat(64)] });
    const second = await run([], deployEnv(dist, unknown.base));
    assert.equal(second.code, 1);
    assert.match(second.stderr, /asked for unknown hash f{64}/);
    assert.ok(!unknown.calls.some((call) => call.url.startsWith("/sites/test-site/releases")));
    await unknown.close();
});

test("retryable HTTP errors are retried once more, then succeed", async () => {
    const dist = makeDist("retry", { "index.html": "<html></html>" });
    let failed = false;
    const server = await startServer({ respond: (call) => {
        if (call.url.endsWith(":populateFiles") && !failed) { failed = true; return { status: 503, body: { error: "unavailable" } }; }
        return undefined;
    } });
    const result = await run([], deployEnv(dist, server.base));
    assert.equal(result.code, 0, result.stderr);
    assert.match(result.stderr, /HTTP 503, retrying/);
    assert.equal(server.calls.filter((call) => call.url.endsWith(":populateFiles")).length, 2);
    await server.close();
});

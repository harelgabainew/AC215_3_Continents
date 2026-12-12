"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const PROJECT = "test-project";
const base = {
    "gcp:project": PROJECT,
    "antagonist-auth:googleClientId": "client-id.apps.googleusercontent.com",
    "antagonist-auth:googleClientSecret": "client-secret",
};

function run(overrides = {}, drop = []) {
    const config = { ...base, ...overrides };
    for (const key of drop) delete config[key];
    const child = spawnSync(process.execPath, [path.join(__dirname, "run-program.js")], {
        env: { ...process.env, AUTH_TEST_CONFIG: JSON.stringify(config) },
        encoding: "utf8",
        timeout: 25000,
    });
    const line = child.stdout.split("\n").find((l) => l.startsWith("RESULT:"));
    assert.ok(line, `no result from child (status ${child.status}): ${child.stderr}`);
    return JSON.parse(line.slice("RESULT:".length));
}
const find = (result, type) => result.registrations.filter((r) => r.type === type);
const one = (result, type) => {
    const matches = find(result, type);
    assert.equal(matches.length, 1, `expected one ${type}`);
    return matches[0];
};
const emails = (list) => ({ "antagonist-auth:allowedEmails": JSON.stringify(list) });

test("access policy defaults to allowlist and public access is explicit", () => {
    assert.equal(run(emails(["a@x.com"])).outputs.accessPolicy, "allowlist");
    const result = run({ "antagonist-auth:accessPolicy": "public" });
    assert.ok(result.ok, result.error);
    assert.equal(result.outputs.accessPolicy, "public");
    assert.deepEqual(result.outputs.allowedEmails, []);
    assert.deepEqual(result.warnings, []);
    assert.equal(one(result, "gcp:identityplatform/config:Config").inputs.signIn.anonymous.enabled, false);
});

test("unknown access policies fail before deployment", () => {
    for (const value of ["all", "*", "pubic"]) {
        const result = run({ "antagonist-auth:accessPolicy": value });
        assert.equal(result.ok, false);
        assert.match(result.error, /accessPolicy must be allowlist or public/);
    }
});

test("allowedEmails are trimmed, lowercased and published as an output", () => {
    const result = run(emails(["  Alice@Example.COM ", "bob@Gmail.com"]));
    assert.ok(result.ok, result.error);
    assert.deepEqual(result.outputs.allowedEmails, ["alice@example.com", "bob@gmail.com"]);
    assert.deepEqual(result.warnings, []);
});

test("allowedEmails keeps order and duplicates as the program does not dedupe", () => {
    const result = run(emails(["a@x.com", "A@X.com", "b@x.com"]));
    assert.ok(result.ok, result.error);
    assert.deepEqual(result.outputs.allowedEmails, ["a@x.com", "a@x.com", "b@x.com"]);
});

test("missing or empty allowedEmails yields an empty list and a warning", () => {
    for (const overrides of [{}, emails([])]) {
        const result = run(overrides);
        assert.ok(result.ok, result.error);
        assert.deepEqual(result.outputs.allowedEmails, []);
        assert.equal(result.warnings.length, 1);
        assert.match(result.warnings[0], /allowedEmails is empty/);
    }
});

test("invalid allowedEmails entries fail the program and name the entries", () => {
    for (const bad of ["not-an-email", "a b@x.com", "@x.com", "a@x", "", "   "]) {
        const result = run(emails(["good@x.com", bad]));
        assert.equal(result.ok, false, `expected failure for ${JSON.stringify(bad)}`);
        assert.match(result.error, /allowedEmails has entries that are not email addresses/);
        assert.ok(result.error.includes(bad.trim().toLowerCase()));
        assert.ok(!result.error.includes("good@x.com"));
    }
});

test("Google is the only enabled sign-in provider", () => {
    const result = run(emails(["a@x.com"]));
    assert.ok(result.ok, result.error);
    const auth = one(result, "gcp:identityplatform/config:Config");
    assert.equal(auth.inputs.project, PROJECT);
    assert.deepEqual(auth.inputs.signIn.email, { enabled: false, passwordRequired: false });
    assert.deepEqual(auth.inputs.signIn.anonymous, { enabled: false });
    assert.deepEqual(auth.inputs.signIn.phoneNumber, { enabled: false });
    assert.equal(auth.inputs.signIn.allowDuplicateEmails, false);
    assert.equal(auth.inputs.client.permissions.disabledUserSignup, false);

    const idps = find(result, "gcp:identityplatform/defaultSupportedIdpConfig:DefaultSupportedIdpConfig");
    assert.equal(idps.length, 1, "only one federated IdP is configured");
    assert.equal(idps[0].inputs.idpId, "google.com");
    assert.equal(idps[0].inputs.enabled, true);
    assert.equal(idps[0].inputs.clientId, base["antagonist-auth:googleClientId"]);
    // The secret arrives wrapped with the Pulumi secret signature.
    assert.equal(idps[0].inputs.clientSecret.value, "client-secret");
    assert.equal(result.outputs.googleProvider, true);
    assert.ok(!find(result, "gcp:identityplatform/oauthIdpConfig:OauthIdpConfig").length);
    assert.ok(!find(result, "gcp:identityplatform/inboundSamlConfig:InboundSamlConfig").length);
});

test("authorized domains hold Firebase domains and localhost, then extra domains", () => {
    const defaults = run(emails(["a@x.com"]));
    const expected = [`${PROJECT}.firebaseapp.com`, `${PROJECT}.web.app`, "localhost"];
    assert.deepEqual(defaults.outputs.authorizedDomains, expected);
    assert.deepEqual(one(defaults, "gcp:identityplatform/config:Config").inputs.authorizedDomains, expected);

    const extra = run({ ...emails(["a@x.com"]), "antagonist-auth:authorizedDomains": JSON.stringify(["app.example.com", "other.example.org"]) });
    assert.ok(extra.ok, extra.error);
    assert.deepEqual(extra.outputs.authorizedDomains, [...expected, "app.example.com", "other.example.org"]);
    assert.deepEqual(one(extra, "gcp:identityplatform/config:Config").inputs.authorizedDomains, extra.outputs.authorizedDomains);
});

test("firebaseConfig output has the web app config shape", () => {
    const result = run(emails(["a@x.com"]));
    assert.ok(result.ok, result.error);
    const app = one(result, "gcp:firebase/webApp:WebApp");
    assert.equal(app.inputs.displayName, "antagonist-web");
    assert.equal(app.inputs.deletionPolicy, "DELETE");
    assert.deepEqual(result.outputs.firebaseConfig, {
        apiKey: "test-api-key",
        authDomain: "test-project.firebaseapp.com",
        projectId: PROJECT,
        appId: "1:123:web:abc",
    });
    assert.ok(result.invokes.includes("gcp:firebase/getWebAppConfig:getWebAppConfig"));
});

test("webAppName config overrides the default web app display name", () => {
    const result = run({ ...emails(["a@x.com"]), "antagonist-auth:webAppName": "custom-web" });
    assert.equal(one(result, "gcp:firebase/webApp:WebApp").inputs.displayName, "custom-web");
});

test("token issuer, audience and project outputs derive from the project", () => {
    const result = run(emails(["a@x.com"]));
    assert.equal(result.outputs.projectId, PROJECT);
    assert.equal(result.outputs.issuer, `https://securetoken.google.com/${PROJECT}`);
    assert.equal(result.outputs.audience, PROJECT);
});

test("required Google APIs are enabled without disabling them on destroy", () => {
    const result = run(emails(["a@x.com"]));
    const services = find(result, "gcp:projects/service:Service");
    assert.deepEqual(services.map((s) => s.inputs.service).sort(), [
        "apikeys.googleapis.com", "firebase.googleapis.com", "identitytoolkit.googleapis.com", "securetoken.googleapis.com",
    ]);
    assert.ok(services.every((s) => s.inputs.disableOnDestroy === false));
});

test("missing required config fails the program", () => {
    for (const [key, pattern] of [
        ["gcp:project", /gcp:project/],
        ["antagonist-auth:googleClientId", /googleClientId/],
        ["antagonist-auth:googleClientSecret", /googleClientSecret/],
    ]) {
        const result = run(emails(["a@x.com"]), [key]);
        assert.equal(result.ok, false, `expected failure without ${key}`);
        assert.match(result.error, pattern);
    }
});

"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");
const pulumi = require("@pulumi/pulumi");

const registrations = [];
pulumi.runtime.setMocks({
    newResource(args) {
        registrations.push({ type: args.type, name: args.name, inputs: args.inputs });
        const state = { ...args.inputs };
        if (args.type === "docker-build:index:Image") state.digest = "sha256:" + "d".repeat(64);
        if (args.type === "gcp:serviceaccount/account:Account") state.email = `${args.inputs.accountId}@test-project.iam.gserviceaccount.com`;
        if (args.type === "gcp:cloudrunv2/service:Service") state.uri = "https://ere-test.run.app";
        return { id: `${args.name}-id`, state };
    },
    call(args) { return args.inputs; },
}, "antagonist-ere", "test", false);
const { createService } = require("../service");

const registry = {
    prefix: pulumi.output("us-central1-docker.pkg.dev/test-project/antagonist-ere"),
    credentials: [{ address: "us-central1-docker.pkg.dev", username: "oauth2accesstoken", password: "x" }],
};
const settings = {
    serviceName: "antagonist-ere", minInstances: 0, maxInstances: 2, cpu: "1", memory: "512Mi",
    requestTimeout: "30s", logLevel: "INFO",
};
const gcsBundle = { kind: "gcs", bucket: pulumi.output("test-bundles"), prefix: "ere/runs/ere-bundle-1/selection" };
const build = (bundle, overrides = {}) => createService({
    project: "test-project", region: "us-central1", repoRoot: "/repo", apis: [], registry, bundle,
    settings: { ...settings, ...overrides },
});
const settle = async (result) => { await pulumi.all([result.service.uri, result.account.email, result.imageRef]).promise(); };
const only = (list, type) => list.filter((r) => r.type === type);

const FILES = ["manifest.json", "profile.json", "report.json"];
function makeBundle(mutate) {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "ere-pulumi-bundle-"));
    for (const name of FILES) fs.writeFileSync(path.join(dir, name), JSON.stringify({ file: name }));
    if (mutate) mutate(dir);
    return dir;
}
async function withBundle(mutate, fn) {
    const dir = makeBundle(mutate);
    try { return await fn(dir); } finally { fs.rmSync(dir, { recursive: true, force: true }); }
}

test("a valid local bundle is accepted and baked into the cloudrun image target", async () => {
    await withBundle(null, async (dir) => {
        const mark = registrations.length;
        const result = build({ kind: "local", path: dir });
        await settle(result);
        const made = registrations.slice(mark);
        const image = only(made, "docker-build:index:Image")[0].inputs;
        assert.equal(image.target, "cloudrun");
        assert.deepEqual(image.context.named, { "ere-bundle": { location: dir } });
        assert.match(image.labels["org.the-antagonist.ere.bundle-sha256"], /^[0-9a-f]{64}$/);
        const service = only(made, "gcp:cloudrunv2/service:Service")[0].inputs;
        assert.equal(service.template.volumes, undefined);
        assert.equal(service.template.containers[0].volumeMounts, undefined);
        assert.equal(only(made, "gcp:storage/bucketIAMMember:BucketIAMMember").length, 0);
    });
});

test("the local bundle hash changes when a served file changes", async () => {
    const labelFor = async (mutate) => withBundle(mutate, async (dir) => {
        const mark = registrations.length;
        await settle(build({ kind: "local", path: dir }));
        return only(registrations.slice(mark), "docker-build:index:Image")[0].inputs.labels["org.the-antagonist.ere.bundle-sha256"];
    });
    const same1 = await labelFor(null);
    const same2 = await labelFor(null);
    const changed = await labelFor((dir) => fs.writeFileSync(path.join(dir, "report.json"), '{"changed":true}'));
    assert.equal(same1, same2);
    assert.notEqual(same1, changed);
});

test("a missing bundle directory or a path that is a file is rejected", () => {
    const missing = path.join(os.tmpdir(), `ere-pulumi-missing-${process.pid}`);
    assert.throws(() => build({ kind: "local", path: missing }), /ERE bundle directory not found/);
    const file = path.join(os.tmpdir(), `ere-pulumi-file-${process.pid}`);
    fs.writeFileSync(file, "x");
    try { assert.throws(() => build({ kind: "local", path: file }), /ERE bundle directory not found/); }
    finally { fs.rmSync(file, { force: true }); }
});

test("a bundle lacking any required file is rejected and the file is named", async () => {
    for (const name of FILES) {
        await withBundle((dir) => fs.rmSync(path.join(dir, name)), (dir) => {
            const mark = registrations.length;
            assert.throws(() => build({ kind: "local", path: dir }), (error) => error.message.includes("lacks regular file(s)") && error.message.includes(name));
            assert.equal(registrations.length, mark, "rejected bundle must not create resources");
        });
    }
    await withBundle((dir) => { for (const name of FILES) fs.rmSync(path.join(dir, name)); }, (dir) =>
        assert.throws(() => build({ kind: "local", path: dir }), /manifest\.json, profile\.json, report\.json/));
});

test("a bundle file that is a symlink or a directory is rejected", async () => {
    await withBundle((dir) => {
        fs.rmSync(path.join(dir, "profile.json"));
        fs.symlinkSync(path.join(dir, "manifest.json"), path.join(dir, "profile.json"));
    }, (dir) => assert.throws(() => build({ kind: "local", path: dir }), /lacks regular file\(s\): profile\.json/));
    await withBundle((dir) => {
        fs.rmSync(path.join(dir, "report.json"));
        fs.mkdirSync(path.join(dir, "report.json"));
    }, (dir) => assert.throws(() => build({ kind: "local", path: dir }), /lacks regular file\(s\): report\.json/));
});

test("gcs bundle serves the plain runtime image with a read-only bucket mount and read-only bucket grant", async () => {
    const mark = registrations.length;
    const result = build(gcsBundle);
    await settle(result);
    const made = registrations.slice(mark);
    const image = only(made, "docker-build:index:Image")[0].inputs;
    assert.equal(image.target, "runtime");
    assert.deepEqual(image.labels, { "org.the-antagonist.ere.bundle-source": "gcs-mount" });
    const service = only(made, "gcp:cloudrunv2/service:Service")[0].inputs;
    assert.equal(service.template.executionEnvironment, "EXECUTION_ENVIRONMENT_GEN2");
    assert.deepEqual(service.template.volumes[0].gcs.mountOptions, ["only-dir=ere/runs/ere-bundle-1/selection"]);
    assert.equal(service.template.volumes[0].gcs.readOnly, true);
    assert.deepEqual(service.template.containers[0].volumeMounts, [{ name: "ere-bundle", mountPath: "/app/ere-bundle" }]);
    const grants = only(made, "gcp:storage/bucketIAMMember:BucketIAMMember");
    assert.equal(grants.length, 1);
    assert.equal(grants[0].inputs.role, "roles/storage.objectViewer");
    assert.equal(grants[0].inputs.bucket, "test-bundles");
    assert.equal(grants[0].inputs.member, "serviceAccount:antagonist-ere-run@test-project.iam.gserviceaccount.com");
});

test("service is private-by-IAM: no public invoker grant, runtime account has no roles of its own, settings applied", async () => {
    const mark = registrations.length;
    await settle(build(gcsBundle, { serviceName: "x".repeat(40), maxInstances: 5, cpu: "2", memory: "1Gi", requestTimeout: "10s", logLevel: "DEBUG" }));
    const made = registrations.slice(mark);
    assert.ok(!made.some((r) => /ServiceIamMember|ServiceIamPolicy|ServiceIamBinding|serviceIam/i.test(r.type)));
    assert.ok(!made.some((r) => JSON.stringify(r.inputs).match(/allUsers|allAuthenticatedUsers/)));
    assert.equal(only(made, "gcp:projects/iAMMember:IAMMember").length, 0);
    assert.equal(only(made, "gcp:serviceaccount/account:Account")[0].inputs.accountId.length, 30);
    const service = only(made, "gcp:cloudrunv2/service:Service")[0].inputs;
    assert.equal(service.deletionProtection, false);
    assert.equal(service.template.timeout, "10s");
    assert.deepEqual(service.template.scaling, { minInstanceCount: 0, maxInstanceCount: 5 });
    const container = service.template.containers[0];
    assert.deepEqual(container.resources.limits, { cpu: "2", memory: "1Gi" });
    assert.deepEqual(container.envs, [{ name: "ERE_ARTIFACT_DIR", value: "/app/ere-bundle" }, { name: "LOG_LEVEL", value: "DEBUG" }]);
    assert.equal(container.ports.containerPort, 8003);
    assert.equal(container.startupProbe.httpGet.path, "/api/v1/ready");
    assert.equal(container.livenessProbe.httpGet.path, "/api/v1/health");
});

const onDemandBuild = (overrides) => createService({
    project: "test-project", region: "us-central1", repoRoot: "/repo", apis: [], registry, bundle: gcsBundle,
    settings: { ...settings, onDemand: true, ...overrides },
    fredSecret: { secretId: pulumi.output("antagonist-api-fred-api-key"), dependsOn: [] },
});
const containerEnvNames = (made) => only(made, "gcp:cloudrunv2/service:Service")[0].inputs.template.containers[0].envs.map((env) => env.name);

test("on-demand without acquisitionTimeoutSeconds keeps the service default (no override env)", async () => {
    const mark = registrations.length;
    await settle(onDemandBuild({}));
    assert.deepEqual(containerEnvNames(registrations.slice(mark)), ["ERE_ARTIFACT_DIR", "LOG_LEVEL", "FRED_API_KEY"]);
});

test("on-demand acquisitionTimeoutSeconds is passed to the container", async () => {
    const mark = registrations.length;
    await settle(onDemandBuild({ acquisitionTimeoutSeconds: 25 }));
    const envs = only(registrations.slice(mark), "gcp:cloudrunv2/service:Service")[0].inputs.template.containers[0].envs;
    assert.deepEqual(envs.find((env) => env.name === "ERE_ACQUISITION_TIMEOUT_SECONDS"), { name: "ERE_ACQUISITION_TIMEOUT_SECONDS", value: "25" });
});


test("new model readiness checks v3 while retaining bundle resources and FRED access", async () => {
    const mark = registrations.length;
    await settle(onDemandBuild({ modelContext: true }));
    const made = registrations.slice(mark);
    const container = only(made, "gcp:cloudrunv2/service:Service")[0].inputs.template.containers[0];
    assert.equal(container.startupProbe.httpGet.path, "/api/v3/ready");
    assert.ok(container.envs.some((env) => env.name === "FRED_API_KEY"));
    assert.ok(only(made, "gcp:storage/bucketIAMMember:BucketIAMMember").length);
});

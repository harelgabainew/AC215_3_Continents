"use strict";

const assert = require("node:assert/strict");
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
    requestTimeout: "30s", logLevel: "INFO", fredSecretId: "antagonist-api-fred-api-key",
};
const build = (overrides = {}) => createService({
    project: "test-project", region: "us-central1", repoRoot: "/repo", apis: [], registry,
    settings: { ...settings, ...overrides },
});
const settle = async (result) => { await pulumi.all([result.service.uri, result.account.email, result.imageRef]).promise(); };
const only = (list, type) => list.filter((r) => r.type === type);
const made = async (overrides) => {
    const mark = registrations.length;
    await settle(build(overrides));
    return registrations.slice(mark);
};
const container = (resources) => only(resources, "gcp:cloudrunv2/service:Service")[0].inputs.template.containers[0];

test("the plain runtime image is deployed with no bundle mount", async () => {
    const resources = await made();
    const image = only(resources, "docker-build:index:Image")[0].inputs;
    assert.equal(image.target, "runtime");
    assert.equal(image.context.named, undefined);
    const service = only(resources, "gcp:cloudrunv2/service:Service")[0].inputs;
    assert.equal(service.template.volumes, undefined);
    assert.equal(service.template.executionEnvironment, undefined);
    assert.equal(container(resources).volumeMounts, undefined);
});

test("the runtime account can read only the FRED secret, which the container receives", async () => {
    const resources = await made();
    const [grant] = only(resources, "gcp:secretmanager/secretIamMember:SecretIamMember");
    assert.equal(grant.inputs.secretId, "antagonist-api-fred-api-key");
    assert.equal(grant.inputs.role, "roles/secretmanager.secretAccessor");
    assert.equal(grant.inputs.member, "serviceAccount:antagonist-ere-run@test-project.iam.gserviceaccount.com");
    assert.deepEqual(container(resources).envs, [
        { name: "LOG_LEVEL", value: "INFO" },
        { name: "FRED_API_KEY", valueSource: { secretKeyRef: { secret: "antagonist-api-fred-api-key", version: "latest" } } },
    ]);
});

test("acquisitionTimeoutSeconds is passed to the container only when set", async () => {
    const envs = container(await made({ acquisitionTimeoutSeconds: 25 })).envs;
    assert.deepEqual(envs.find((env) => env.name === "ERE_ACQUISITION_TIMEOUT_SECONDS"), { name: "ERE_ACQUISITION_TIMEOUT_SECONDS", value: "25" });
});

test("service is private-by-IAM: no public invoker grant, runtime account has no roles of its own, settings applied", async () => {
    const resources = await made({ serviceName: "x".repeat(40), maxInstances: 5, cpu: "2", memory: "1Gi", requestTimeout: "10s", logLevel: "DEBUG" });
    assert.ok(!resources.some((r) => /ServiceIamMember|ServiceIamPolicy|ServiceIamBinding|serviceIam/i.test(r.type)));
    assert.ok(!resources.some((r) => JSON.stringify(r.inputs).match(/allUsers|allAuthenticatedUsers/)));
    assert.equal(only(resources, "gcp:projects/iAMMember:IAMMember").length, 0);
    assert.equal(only(resources, "gcp:serviceaccount/account:Account")[0].inputs.accountId.length, 30);
    const service = only(resources, "gcp:cloudrunv2/service:Service")[0].inputs;
    assert.equal(service.deletionProtection, false);
    assert.equal(service.template.timeout, "10s");
    assert.deepEqual(service.template.scaling, { minInstanceCount: 0, maxInstanceCount: 5 });
    const main = container(resources);
    assert.deepEqual(main.resources.limits, { cpu: "2", memory: "1Gi" });
    assert.equal(main.ports.containerPort, 8003);
    assert.equal(main.startupProbe.httpGet.path, "/api/v2/ready");
    assert.equal(main.livenessProbe.httpGet.path, "/api/v1/health");
});

"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const pulumi = require("@pulumi/pulumi");
const serviceModule = require("@pulumi/gcp/cloudrunv2/service");
const registrations = [];
// The mocks do not see resource options, so record the ones the stack passes to the service.
const serviceOptions = [];
const { Service } = serviceModule;
serviceModule.Service = class extends Service {
    constructor(name, args, opts) {
        super(name, args, opts);
        serviceOptions.push(opts);
    }
};
pulumi.runtime.setMocks({
    newResource(args) {
        registrations.push(args);
        if (args.type === "pulumi:pulumi:StackReference") return { id: args.name, state: { ...args.inputs, outputs: {
            ragImage: "old-data-image", chromaUrl: "http://10.2.0.4:8000", network: "existing-network",
            subnetwork: "existing-subnet", chromaClientTag: "existing-chroma-client",
        }, secretOutputNames: [] } };
        return { id: `${args.name}-id`, state: { ...args.inputs, email: "rag@test-project.iam.gserviceaccount.com", uri: "https://rag.run.app" } };
    },
    call(args) { return args.inputs; },
}, "antagonist-rag", "dev", false);
pulumi.runtime.setAllConfig({
    "gcp:project": "test-project", "antagonist-rag:dataStack": "existing-org/antagonist-data/dev",
    "antagonist-rag:rerankerMode": "active",
    "antagonist-rag:rerankerReleaseUri": "gs://antagonist-reranker-releases/rag",
});

test("a release location reads the bucket with a prefix-scoped, non-authoritative read grant", async () => {
    const stack = require("../index");
    const [, , image] = await pulumi.all([stack.url, stack.serviceAccount, stack.image]).promise();
    assert.equal(image, "old-data-image");
    assert.equal(stack.rerankerReleaseUri, "gs://antagonist-reranker-releases/rag");
    const service = registrations.find((item) => item.type === "gcp:cloudrunv2/service:Service").inputs;
    const envs = Object.fromEntries(service.template.containers[0].envs.map((env) => [env.name, env.value]));
    assert.equal(envs.RERANKER_MODE, "active");
    assert.equal(envs.RERANKER_RELEASE_URI, "gs://antagonist-reranker-releases/rag");
    assert.ok(!("RERANKER_REFRESH_INVOKERS" in envs));
    assert.ok(!("RERANKER_RELEASE_POLL_SECONDS" in envs));
    assert.ok(!("rerankerRefreshInvokers" in stack));
    const iam = registrations.filter((item) => item.type.includes("Iam") || item.type.includes("IAM"));
    assert.deepEqual(iam.map((item) => item.type), ["gcp:storage/bucketIAMMember:BucketIAMMember"]);
    const grant = iam[0].inputs;
    assert.equal(grant.bucket, "antagonist-reranker-releases");
    assert.equal(grant.role, "roles/storage.objectViewer");
    assert.equal(grant.member, "serviceAccount:rag@test-project.iam.gserviceaccount.com");
    assert.equal(grant.condition.expression,
        'resource.name.startsWith("projects/_/buckets/antagonist-reranker-releases/objects/rag/")');
    assert.ok(!registrations.some((item) => item.type.includes("docker") || item.type.includes("Job")));
});

test("the service ignores the pipeline's reranker-publish label and fixes neither revision nor traffic", async () => {
    const stack = require("../index");
    await pulumi.all([stack.url]).promise();
    assert.equal(serviceOptions.length, 1);
    // Bracketed, quoted key: the label name has a dash.
    assert.deepEqual(serviceOptions[0].ignoreChanges, ['template.labels["reranker-publish"]']);
    assert.ok(Array.isArray(serviceOptions[0].dependsOn) && serviceOptions[0].dependsOn.length > 0);
    const service = registrations.find((item) => item.type === "gcp:cloudrunv2/service:Service").inputs;
    assert.ok(!("labels" in service.template) && !("revision" in service.template) && !("traffics" in service));
});

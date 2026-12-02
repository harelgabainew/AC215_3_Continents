"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const pulumi = require("@pulumi/pulumi");
const registrations = [];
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
    "antagonist-rag:rerankerRefreshInvokers": '["reranker-pipeline@test-project.iam.gserviceaccount.com","other-sa@test-project.iam.gserviceaccount.com"]',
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
    assert.equal(envs.RERANKER_REFRESH_INVOKERS, "reranker-pipeline@test-project.iam.gserviceaccount.com,other-sa@test-project.iam.gserviceaccount.com");
    assert.ok(!("RERANKER_RELEASE_POLL_SECONDS" in envs));
    assert.deepEqual(stack.rerankerRefreshInvokers, ["reranker-pipeline@test-project.iam.gserviceaccount.com", "other-sa@test-project.iam.gserviceaccount.com"]);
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

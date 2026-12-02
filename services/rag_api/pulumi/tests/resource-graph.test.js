"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const pulumi = require("@pulumi/pulumi");
const registrations = [];
const image = "us-central1-docker.pkg.dev/test-project/antagonist-data/rag@sha256:" + "a".repeat(64);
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
    "antagonist-rag:imageDigest": image, "antagonist-rag:rerankerMode": "active",
    "antagonist-rag:rerankerManifestSha256": "b".repeat(64), "antagonist-rag:rerankerModelVersion": "cross-encoder-16cd8f0835fdc919",
});

test("model image promotion retains the existing private service and Chroma network", async () => {
    const stack = require("../index");
    await pulumi.all([stack.url, stack.serviceAccount, stack.image]).promise();
    const service = registrations.find((item) => item.type === "gcp:cloudrunv2/service:Service").inputs;
    assert.equal(service.name, "antagonist-rag");
    assert.equal(service.template.containers[0].image, image);
    assert.deepEqual(service.template.vpcAccess.networkInterfaces, [{ network: "existing-network", subnetwork: "existing-subnet", tags: ["existing-chroma-client"] }]);
    const envs = service.template.containers[0].envs;
    assert.equal(envs.find((env) => env.name === "CHROMA_URL").value, "http://10.2.0.4:8000");
    assert.equal(envs.find((env) => env.name === "RERANKER_MODE").value, "active");
    assert.equal(envs.find((env) => env.name === "RERANKER_MODEL_PATH").value, "/app/artifacts/series-reranker-v1");
    assert.ok(!envs.some((env) => env.name === "RERANKER_RELEASE_URI" || env.name === "RERANKER_REFRESH_INVOKERS"));
    assert.ok(!registrations.some((item) => /iam/i.test(item.type) || item.type.includes("docker") || item.type.includes("Job")));
    assert.equal(stack.rerankerModelVersion, "cross-encoder-16cd8f0835fdc919");
});

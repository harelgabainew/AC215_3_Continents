"use strict";
const assert = require("node:assert/strict");
const path = require("node:path");
const test = require("node:test");
const pulumi = require("@pulumi/pulumi");
const resources = [];
pulumi.runtime.setMocks({
    newResource(args) {
        resources.push(args);
        const state = { ...args.inputs };
        if (args.type === "docker-build:index:Image") state.digest = "sha256:" + "d".repeat(64);
        if (args.type === "gcp:serviceaccount/account:Account") state.email = `${args.inputs.accountId}@test-project.iam.gserviceaccount.com`;
        return { id: `${args.name}-id`, state };
    },
    call(args) { return args.inputs; },
}, "reranker-vertex-ai", "test", false);
const { createPipeline, imageRepository } = require("../pipeline");

test("full pipeline pins both training images and keeps the strict gate before publication", async () => {
    const result = createPipeline({
        project: "test-project", region: "us-central1", repoRoot: path.resolve(__dirname, "../../../../.."), apis: [],
        registry: { repository: { name: pulumi.output("images") }, prefix: pulumi.output("us-central1-docker.pkg.dev/test-project/images"), credentials: [] },
        settings: { bucketName: "test-training-runs", releasesBucketName: "test-releases", wandbApiKey: pulumi.secret("test-only"),
            runKind: "full", paused: false, schedule: "0 6 1 * *", timeZone: "Etc/UTC", minMrrGain: 0.02 },
    });
    await pulumi.all([result.schedulerJob.httpTarget, result.cpuImageRef, result.gpuImageRef]).promise();
    const job = resources.find(r => r.type === "gcp:cloudscheduler/job:Job").inputs;
    const body = JSON.parse(Buffer.from(job.httpTarget.body, "base64").toString("utf8"));
    assert.equal(job.paused, false);
    assert.equal(body.runtimeConfig.parameterValues.run_kind, "full");
    assert.equal(body.runtimeConfig.parameterValues.min_mrr_gain, 0.02);
    const graph = body.pipelineSpec;
    const tasks = graph.root.dag.tasks;
    assert.deepEqual(tasks["check-data"].dependentTasks, ["guard"]);
    const training = Object.values(tasks).find(t => t.taskInfo.name === "train-if-needed");
    assert.match(training.triggerPolicy.condition, /check-data-decision.*== ['"]train['"]/);
    const children = Object.values(graph.components[training.componentRef.name].dag.tasks);
    assert.equal(children.filter(t => t.taskInfo.name.startsWith("cpu-") || t.taskInfo.name.startsWith("gpu-")).length, 6);
    assert.deepEqual(children.find(t => t.taskInfo.name === "gate").dependentTasks, ["compare"]);
    assert.match(children.find(t => t.taskInfo.name === "publish-if-full-run").triggerPolicy.condition,
        /gate-decision.*== ['"]publish['"]/);
    const spec = JSON.stringify(body.pipelineSpec);
    assert.ok(!spec.includes("__RERANKER_"));
    assert.ok(spec.includes("@sha256:" + "d".repeat(64)));
    assert.ok(spec.includes("publish") && spec.includes("gate"));
    const buckets = resources.filter(r => r.type === "gcp:storage/bucket:Bucket");
    assert.equal(buckets.length, 2);
    for (const bucket of buckets) {
        assert.equal(bucket.inputs.publicAccessPrevention, "enforced");
        assert.equal(bucket.inputs.forceDestroy, false);
        assert.equal(bucket.inputs.versioning.enabled, true);
    }
});

test("registry access is tied to the selected RAG image repository", () => {
    assert.deepEqual(imageRepository("us-central1-docker.pkg.dev/project/rag/image@sha256:abc"),
        { location: "us-central1", project: "project", repository: "rag" });
    assert.throws(() => imageRepository("docker.io/public/image"), /Artifact Registry/);
});

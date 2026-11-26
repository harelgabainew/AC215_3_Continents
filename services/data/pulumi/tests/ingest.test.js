"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const path = require("node:path");
const { loadStack, DIGEST } = require("./helpers");

test("rag-image builds the cloudrun target and pushes to the data repository (mocked)", async () => {
    const { byName, byType } = await loadStack();
    const img = byName("rag-image");
    assert.equal(img.type, "docker-build:index:Image");
    assert.equal(byType("docker-build:index:Image").length, 1);
    assert.equal(img.inputs.target, "cloudrun");
    assert.equal(img.inputs.push, true);
    assert.deepEqual(img.inputs.platforms, ["linux/amd64"]);
    assert.match(img.inputs.dockerfile.location, /services[\\/]rag_api[\\/]Dockerfile$/);
    assert.ok(path.isAbsolute(img.inputs.context.location));
    assert.deepEqual(img.inputs.tags, ["us-central1-docker.pkg.dev/test-project/antagonist-data/rag:latest"]);
    // Best-effort registry build cache in the same repository.
    const cache = "us-central1-docker.pkg.dev/test-project/antagonist-data/rag:buildcache";
    assert.deepEqual(img.inputs.cacheFrom, [{ registry: { ref: cache } }]);
    assert.deepEqual(img.inputs.cacheTo, [
        { registry: { ref: cache, mode: "max", imageManifest: true, ociMediaTypes: true, ignoreError: true } },
    ]);
    // The registry credentials contain the access token, so they are a secret.
    const creds = img.inputs.registries.value;
    assert.equal(creds[0].address, "us-central1-docker.pkg.dev");
    assert.equal(creds[0].username, "oauth2accesstoken");
    assert.equal(creds[0].password, "fake-token");
    assert.ok("4dabf18193072939515e22adb298388d" in img.inputs.registries, "wrapped as a secret");
});

test("Artifact Registry repo for images exists and the access token is only fetched via mock", async () => {
    const { byName, calls } = await loadStack();
    const repo = byName("images").inputs;
    assert.equal(repo.format, "DOCKER");
    assert.equal(repo.repositoryId, "antagonist-data");
    assert.equal(repo.location, "us-central1");
    assert.ok(calls.some((c) => c.token === "gcp:organizations/getClientConfig:getClientConfig"));
});

test("ingest job uses the digest image, client network tag and PRIVATE_RANGES_ONLY egress", async () => {
    const { byName, stack } = await loadStack();
    const job = byName("ingest").inputs;
    const tpl = job.template.template;
    const c = tpl.containers[0];
    assert.equal(c.image, `us-central1-docker.pkg.dev/test-project/antagonist-data/rag@${DIGEST}`);
    assert.deepEqual(c.commands, ["python"]);
    assert.deepEqual(c.args, ["-m", "services.rag_api.ingest"]);
    assert.deepEqual(c.resources.limits, { cpu: "2", memory: "8Gi" });
    assert.equal(tpl.timeout, "3600s");
    assert.equal(tpl.maxRetries, 1);
    assert.equal(job.template.taskCount, 1);
    assert.deepEqual(tpl.vpcAccess.networkInterfaces.map((n) => n.tags), [["chroma-client"]]);
    assert.equal(tpl.vpcAccess.egress, "PRIVATE_RANGES_ONLY");
    assert.equal(c.envs.find((e) => e.name === "CHROMA_URL").value, "http://10.20.0.10:8000");
    assert.ok(!c.envs.some((e) => e.name === "HF_HOME"), "must not override the baked HF cache");
    assert.equal(job.deletionProtection, false);
    assert.equal(await require("@pulumi/pulumi").output(stack.ragImage).promise(), c.image);
});

test("ingest service account has no project IAM roles and the job runs as it", async () => {
    const { byName, byType } = await loadStack();
    const iam = byType("gcp:projects/iAMMember:IAMMember").concat(byType("gcp:projects/iAMBinding:IAMBinding"));
    // Only the Chroma VM account gets project roles.
    assert.ok(iam.length > 0);
    for (const r of iam) assert.match(String(r.name), /^chroma-vm-/);
    for (const r of byType("gcp:serviceaccount/iAMMember:IAMMember")) assert.ok(!/ingest/.test(r.name));
    const acct = byName("ingest-runtime").inputs;
    assert.equal(acct.accountId, "antagonist-ingest-run");
    assert.equal(byName("ingest").inputs.template.template.serviceAccount, "antagonist-ingest-run@test-project.iam.gserviceaccount.com");
    // Job is never invoked publicly.
    assert.equal(byType("gcp:cloudrunv2/jobIamMember:JobIamMember").length, 0);
});

test("ingest settings are configurable", async () => {
    const { byName } = await loadStack({
        "gcp:project": "test-project",
        "antagonist-data:ingestMemory": "4Gi",
        "antagonist-data:ingestCpu": "1",
        "antagonist-data:logLevel": "DEBUG",
        "antagonist-data:ingestJobName": "my-ingest",
    });
    const job = byName("ingest").inputs;
    assert.equal(job.name, "my-ingest");
    const c = job.template.template.containers[0];
    assert.deepEqual(c.resources.limits, { cpu: "1", memory: "4Gi" });
    assert.equal(c.envs.find((e) => e.name === "LOG_LEVEL").value, "DEBUG");
});

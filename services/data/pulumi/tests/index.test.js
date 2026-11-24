"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const { loadStack } = require("./helpers");

test("stack outputs expose what the API stack consumes", async () => {
    const { stack } = await loadStack();
    const { output } = require("@pulumi/pulumi");
    const v = (o) => output(o).promise();
    assert.equal(stack.project, "test-project");
    assert.equal(stack.region, "us-central1");
    assert.equal(await v(stack.chromaUrl), "http://10.20.0.10:8000");
    assert.equal(stack.chromaClientTag, "chroma-client");
    assert.equal(await v(stack.chromaImage), "us-central1-docker.pkg.dev/test-project/dockerhub/chromadb/chroma:1.5.9");
    assert.match(await v(stack.ragImage), /^us-central1-docker\.pkg\.dev\/test-project\/antagonist-data\/rag@sha256:/);
    assert.equal(await v(stack.ingestCommand), "gcloud run jobs execute antagonist-ingest --region us-central1 --project test-project --wait");
    for (const key of ["network", "subnetwork", "chromaInstance", "chromaZone", "ingestJob", "ingestServiceAccount"]) assert.ok(key in stack, key);
});

test("required Google APIs are enabled without disabling on destroy", async () => {
    const { byType } = await loadStack();
    const services = byType("gcp:projects/service:Service");
    assert.deepEqual(
        services.map((s) => s.inputs.service).sort(),
        ["artifactregistry.googleapis.com", "compute.googleapis.com", "iam.googleapis.com", "run.googleapis.com"],
    );
    for (const s of services) assert.equal(s.inputs.disableOnDestroy, false);
});

test("no resource is exposed publicly", async () => {
    const { registrations } = await loadStack();
    const text = JSON.stringify(registrations.map((r) => r.inputs));
    assert.ok(!text.includes("allUsers") && !text.includes("allAuthenticatedUsers"));
    assert.ok(!text.includes("0.0.0.0/0"));
    assert.ok(!registrations.some((r) => r.type === "gcp:compute/address:Address" && r.inputs.addressType === "EXTERNAL"));
});

test("region and project follow the gcp config", async () => {
    const { byName } = await loadStack({ "gcp:project": "other-project", "gcp:region": "europe-west1" });
    assert.equal(byName("chroma").inputs.zone, "europe-west1-a");
    assert.equal(byName("chroma").inputs.project, "other-project");
    assert.equal(byName("images").inputs.location, "europe-west1");
});

"use strict";

const assert = require("node:assert/strict");
const test = require("node:test");
const { runProgram, ofType } = require("./helpers/run");

const SERVICE = "gcp:cloudrunv2/service:Service";

test("default stack deploys the on-demand service and the outputs the API stack reads", () => {
    const run = runProgram();
    assert.equal(run.error, undefined, run.error);
    const services = ofType(run, SERVICE);
    assert.equal(services.length, 1);
    assert.equal(services[0].inputs.name, "antagonist-ere");
    assert.equal(run.outputs.project, "test-project");
    assert.equal(run.outputs.region, "us-central1");
    assert.equal(run.outputs.url, "https://ere-test.run.app");
    assert.equal(run.outputs.serviceName, "antagonist-ere");
    assert.equal(run.outputs.serviceAccount, "antagonist-ere-run@test-project.iam.gserviceaccount.com");
    assert.match(run.outputs.image, /\/antagonist-ere\/ere@sha256:d{64}$/);
});

test("no pipeline, bundle bucket or scheduler resources remain", () => {
    const run = runProgram();
    for (const type of [
        "gcp:storage/bucket:Bucket", "gcp:storage/bucketIAMMember:BucketIAMMember",
        "gcp:storage/bucketObject:BucketObject", "gcp:cloudscheduler/job:Job",
    ]) {
        assert.equal(ofType(run, type).length, 0, type);
    }
    assert.equal(ofType(run, "gcp:serviceaccount/account:Account").length, 1);
    for (const key of ["bucket", "bundleRoot", "bundleSource", "runCommand", "onDemandEnabled"]) {
        assert.ok(!(key in run.outputs), `${key} output must be absent`);
    }
});

test("required Google APIs and the image repository are declared", () => {
    const run = runProgram();
    const services = ofType(run, "gcp:projects/service:Service").map((r) => r.inputs.service).sort();
    assert.deepEqual(services, [
        "artifactregistry.googleapis.com", "iam.googleapis.com", "run.googleapis.com", "secretmanager.googleapis.com",
    ]);
    assert.ok(ofType(run, "gcp:projects/service:Service").every((r) => r.inputs.disableOnDestroy === false));
    const repo = ofType(run, "gcp:artifactregistry/repository:Repository")[0].inputs;
    assert.equal(repo.repositoryId, "antagonist-ere");
    assert.equal(repo.format, "DOCKER");
});

test("the FRED secret is configurable", () => {
    const run = runProgram({ "antagonist-ere:fredSecretId": "other-secret" });
    assert.equal(run.error, undefined, run.error);
    const grant = ofType(run, "gcp:secretmanager/secretIamMember:SecretIamMember")[0].inputs;
    assert.equal(grant.secretId, "other-secret");
    const env = ofType(run, SERVICE)[0].inputs.template.containers[0].envs.find((e) => e.name === "FRED_API_KEY");
    assert.equal(env.valueSource.secretKeyRef.secret, "other-secret");
});

test("acquisitionTimeoutSeconds outside zero to 110 is rejected", () => {
    for (const bad of ["0", "-1", "111"]) {
        const run = runProgram({ "antagonist-ere:acquisitionTimeoutSeconds": bad });
        assert.match(run.error || "", /acquisitionTimeoutSeconds must be greater than 0 and at most 110/, `accepted ${bad}`);
    }
    assert.equal(runProgram({ "antagonist-ere:acquisitionTimeoutSeconds": "110" }).error, undefined);
});

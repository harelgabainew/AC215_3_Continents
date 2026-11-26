"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");
const { runProgram, ofType, byName } = require("./helpers/run");

const SERVICE = "gcp:cloudrunv2/service:Service";

test("default stack deploys pipeline infrastructure only, with the scheduler paused", () => {
    const run = runProgram();
    assert.equal(run.error, undefined, run.error);
    assert.equal(ofType(run, SERVICE).length, 0, "no ERE service without bundleRun/bundlePath");
    assert.equal(ofType(run, "gcp:serviceaccount/account:Account").length, 1);
    assert.equal(byName(run, "ere-pipeline-run").inputs.paused, true);
    for (const key of ["url", "serviceName", "image", "serviceAccount", "bundleSource"]) {
        assert.ok(!(key in run.outputs), `${key} output must be absent`);
    }
    assert.equal(run.outputs.project, "test-project");
    assert.equal(run.outputs.region, "us-central1");
    assert.equal(run.outputs.bucket, "test-project-ere-bundles");
    assert.equal(run.outputs.bundleRoot, "gs://test-project-ere-bundles/ere/runs");
    assert.equal(run.outputs.pipelineRoot, "gs://test-project-ere-bundles/pipeline-root");
    assert.match(run.outputs.runCommand, /scheduler jobs resume ere-pipeline-run .*jobs run ere-pipeline-run .*jobs pause ere-pipeline-run/);
});

test("scheduler is unpaused only when config sets paused=false", () => {
    assert.equal(byName(runProgram({ "antagonist-ere:paused": "false" }), "ere-pipeline-run").inputs.paused, false);
    assert.equal(byName(runProgram({ "antagonist-ere:paused": "true" }), "ere-pipeline-run").inputs.paused, true);
});

test("required Google APIs and the image repository are declared", () => {
    const run = runProgram();
    const services = ofType(run, "gcp:projects/service:Service").map((r) => r.inputs.service).sort();
    assert.deepEqual(services, [
        "aiplatform.googleapis.com", "artifactregistry.googleapis.com", "cloudscheduler.googleapis.com",
        "iam.googleapis.com", "run.googleapis.com", "secretmanager.googleapis.com", "storage.googleapis.com",
    ]);
    assert.ok(ofType(run, "gcp:projects/service:Service").every((r) => r.inputs.disableOnDestroy === false));
    const repo = ofType(run, "gcp:artifactregistry/repository:Repository")[0].inputs;
    assert.equal(repo.repositoryId, "antagonist-ere");
    assert.equal(repo.format, "DOCKER");
});

test("bundleRun creates the ERE service reading that run's selection from the stack bucket", () => {
    const run = runProgram({ "antagonist-ere:bundleRun": "ere-bundle-20261108120000" });
    assert.equal(run.error, undefined, run.error);
    const services = ofType(run, SERVICE);
    assert.equal(services.length, 1);
    const service = services[0].inputs;
    assert.equal(service.name, "antagonist-ere");
    assert.equal(service.template.volumes[0].gcs.bucket, "test-project-ere-bundles");
    assert.equal(service.template.volumes[0].gcs.readOnly, true);
    assert.equal(run.outputs.url, "https://ere-test.run.app");
    assert.equal(run.outputs.serviceName, "antagonist-ere");
    assert.equal(run.outputs.bundleSource, "gs://test-project-ere-bundles/ere/runs/ere-bundle-20261108120000/selection");
    assert.deepEqual(service.template.volumes[0].gcs.mountOptions, ["only-dir=ere/runs/ere-bundle-20261108120000/selection"]);
    // The scheduler stays paused: promoting a bundle does not start runs.
    assert.equal(byName(run, "ere-pipeline-run").inputs.paused, true);
});

test("bundleRun and bundlePath together are rejected", () => {
    const run = runProgram({ "antagonist-ere:bundleRun": "ere-bundle-1", "antagonist-ere:bundlePath": "somewhere" });
    assert.match(run.error, /either bundleRun or bundlePath, not both/);
});

test("malformed bundleRun names are rejected", () => {
    for (const bad of ["UPPER", "-leading", "has space", "a/b", "x".repeat(129)]) {
        const run = runProgram({ "antagonist-ere:bundleRun": bad });
        assert.match(run.error || "", /bundleRun must be a Vertex pipeline job name/, `accepted ${bad}`);
    }
});

test("bundlePath pointing at a missing directory is rejected before any service is created", () => {
    const run = runProgram({ "antagonist-ere:bundlePath": "does/not/exist-bundle" });
    assert.match(run.error, /ERE bundle directory not found/);
});

test("bucket name, schedule, time zone and FRED secret settings are configurable", () => {
    const run = runProgram({
        "antagonist-ere:bucketName": "custom-bucket", "antagonist-ere:schedule": "0 0 * * 1",
        "antagonist-ere:timeZone": "America/New_York", "antagonist-ere:fredSecretId": "other-secret",
    });
    assert.equal(run.outputs.bucket, "custom-bucket");
    const job = byName(run, "ere-pipeline-run").inputs;
    assert.equal(job.schedule, "0 0 * * 1");
    assert.equal(job.timeZone, "America/New_York");
    assert.match(run.outputs.fredSecret, /^projects\/test-project\/secrets\/other-secret\/versions\/latest$/);
});

test("bundlePath with a valid local bundle creates the service from the baked-in bundle", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "ere-pulumi-index-bundle-"));
    try {
        for (const name of ["manifest.json", "profile.json", "report.json"]) fs.writeFileSync(path.join(dir, name), "{}");
        const run = runProgram({ "antagonist-ere:bundlePath": dir });
        assert.equal(run.error, undefined, run.error);
        assert.equal(ofType(run, SERVICE).length, 1);
        assert.equal(ofType(run, "docker-build:index:Image").find((r) => r.name === "ere-image").inputs.target, "cloudrun");
        assert.equal(run.outputs.bundleSource, dir);
        assert.equal(ofType(run, "gcp:storage/bucketIAMMember:BucketIAMMember").filter((r) => r.name === "ere-bundle-reader").length, 0);
    } finally {
        fs.rmSync(dir, { recursive: true, force: true });
    }
});

test("bundlePath with an incomplete local bundle is rejected", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "ere-pulumi-index-bad-"));
    try {
        fs.writeFileSync(path.join(dir, "manifest.json"), "{}");
        const run = runProgram({ "antagonist-ere:bundlePath": dir });
        assert.match(run.error, /lacks regular file\(s\): profile\.json, report\.json/);
    } finally {
        fs.rmSync(dir, { recursive: true, force: true });
    }
});

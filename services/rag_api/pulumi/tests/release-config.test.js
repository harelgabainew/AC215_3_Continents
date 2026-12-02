"use strict";

const test = require("node:test");
const assert = require("node:assert/strict");
const { readReleaseSettings } = require("../release-config");
const context = { project: "the-antagonist-513806", region: "us-central1" };
const settings = (values = {}) => readReleaseSettings({ get: (key) => values[key] }, context);
const reviewed = {
    imageDigest: `us-central1-docker.pkg.dev/${context.project}/antagonist-data/rag@sha256:${"a".repeat(64)}`,
    rerankerManifestSha256: "b".repeat(64), rerankerModelVersion: "cross-encoder-16cd8f0835fdc919",
};

test("existing stack preserves its data image and disabled reranker", () => {
    const value = settings();
    assert.equal(value.imageDigest, undefined);
    assert.equal(value.mode, "off");
    assert.equal(value.modelPath, "/app/artifacts/series-reranker-v1");
});

test("active and shadow promotions require complete immutable provenance", () => {
    for (const rerankerMode of ["active", "shadow"]) {
        assert.equal(settings({ ...reviewed, rerankerMode }).mode, rerankerMode);
        for (const key of Object.keys(reviewed)) {
            const candidate = { ...reviewed, rerankerMode };
            delete candidate[key];
            assert.throws(() => settings(candidate), /requires/);
        }
    }
});

test("mutable, cross-project and malformed promotion references fail closed", () => {
    for (const imageDigest of ["registry/rag:latest", reviewed.imageDigest.replace(context.project, "another-project"), reviewed.imageDigest.replace("sha256:", "sha256:x")]) {
        assert.throws(() => settings({ ...reviewed, imageDigest }), /imageDigest/);
    }
    assert.throws(() => settings({ ...reviewed, rerankerMode: "automatic" }), /rerankerMode/);
    assert.throws(() => settings({ ...reviewed, rerankerModelPath: "/app/../credentials" }), /rerankerModelPath/);
    assert.throws(() => settings({ ...reviewed, rerankerManifestSha256: "short" }), /SHA-256/);
    assert.throws(() => settings({ ...reviewed, rerankerModelVersion: "latest" }), /exported weights/);
});

test("a Cloud Storage release location enables reranking without a baked image", () => {
    for (const rerankerMode of ["active", "shadow"]) {
        const value = settings({ rerankerMode, rerankerReleaseUri: "gs://antagonist-reranker-releases" });
        assert.equal(value.mode, rerankerMode);
        assert.equal(value.imageDigest, undefined);
        assert.equal(value.releaseBucket, "antagonist-reranker-releases");
        assert.equal(value.releasePrefix, undefined);
        assert.equal(value.releasePollSeconds, 300);
    }
    const prefixed = settings({ rerankerMode: "active", rerankerReleaseUri: "gs://releases.example/rag/reranker", rerankerReleasePollSeconds: "0" });
    assert.equal(prefixed.releaseBucket, "releases.example");
    assert.equal(prefixed.releasePrefix, "rag/reranker");
    assert.equal(prefixed.releasePollSeconds, 0);
    const both = settings({ ...reviewed, rerankerMode: "active", rerankerReleaseUri: "gs://antagonist-reranker-releases" });
    assert.equal(both.imageDigest, reviewed.imageDigest);
    assert.equal(both.releaseUri, "gs://antagonist-reranker-releases");
    assert.equal(settings({ ...reviewed, rerankerMode: "active" }).releaseUri, undefined);
});

test("a release location does not relax baked provenance validation", () => {
    const release = { rerankerMode: "active", rerankerReleaseUri: "gs://antagonist-reranker-releases" };
    assert.throws(() => settings({ ...release, imageDigest: "registry/rag:latest" }), /imageDigest/);
    assert.throws(() => settings({ ...release, rerankerManifestSha256: "short" }), /SHA-256/);
    assert.throws(() => settings({ ...release, rerankerModelVersion: "latest" }), /exported weights/);
    assert.throws(() => settings({ rerankerMode: "active" }), /requires/);
});

test("malformed release locations and poll intervals fail closed", () => {
    for (const rerankerReleaseUri of [
        "gs://antagonist-reranker-releases/", "gs://antagonist-reranker-releases/a//b",
        "gs://antagonist-reranker-releases/../other", "gs://antagonist-reranker-releases/a/..",
        "gs://antagonist-reranker-releases/./a", "gs://Upper-Case", "gs://ab", "s3://bucket",
        "https://storage.googleapis.com/bucket", "gs://bucket/with space", "gs://bucket/a?b", 'gs://bucket/a"b', "gs://bucket/a\\b",
    ]) {
        assert.throws(() => settings({ rerankerMode: "active", rerankerReleaseUri }), /rerankerReleaseUri/, rerankerReleaseUri);
    }
    for (const rerankerReleasePollSeconds of ["-1", "1.5", "five", "", "86401"]) {
        assert.throws(() => settings({ rerankerMode: "active", rerankerReleaseUri: "gs://antagonist-reranker-releases", rerankerReleasePollSeconds }), /rerankerReleasePollSeconds/);
    }
    assert.throws(() => settings({ rerankerReleasePollSeconds: "60" }), /requires rerankerReleaseUri/);
    assert.throws(() => settings({ rerankerReleaseUri: "gs://antagonist-reranker-releases" }), /requires rerankerMode/);
    for (const [text, seconds] of [["0", 0], ["007", 7], ["86400", 86400]]) {
        assert.equal(settings({ rerankerMode: "shadow", rerankerReleaseUri: "gs://antagonist-reranker-releases", rerankerReleasePollSeconds: text }).releasePollSeconds, seconds);
    }
});

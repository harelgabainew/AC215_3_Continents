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

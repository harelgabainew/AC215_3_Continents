"use strict";

// Pure promotion validation. Existing stacks retain the data stack image and
// reranking off until an operator supplies a reviewed, immutable model image.
function readReleaseSettings(config, { project, region }) {
    const imageDigest = config.get("imageDigest");
    if (imageDigest && (!/^[a-z0-9][a-z0-9./:_-]*@sha256:[a-f0-9]{64}$/.test(imageDigest)
        || !imageDigest.startsWith(`${region}-docker.pkg.dev/${project}/`))) {
        throw new Error("imageDigest must be an immutable Artifact Registry reference in this stack's existing project and region.");
    }
    const mode = config.get("rerankerMode") || "off";
    if (!["off", "shadow", "active"].includes(mode)) throw new Error("rerankerMode must be off, shadow or active.");
    const modelPath = config.get("rerankerModelPath") || "/app/artifacts/series-reranker-v1";
    if (!/^\/app\/[A-Za-z0-9_./-]+$/.test(modelPath) || modelPath.split("/").includes("..")) {
        throw new Error("rerankerModelPath must be a local path inside /app without parent traversal.");
    }
    const manifestSha256 = config.get("rerankerManifestSha256");
    const modelVersion = config.get("rerankerModelVersion");
    if (manifestSha256 && !/^[a-f0-9]{64}$/.test(manifestSha256)) throw new Error("rerankerManifestSha256 must be a full SHA-256.");
    if (modelVersion && !/^cross-encoder-[a-f0-9]{16}$/.test(modelVersion)) throw new Error("rerankerModelVersion must identify the exported weights.");
    if (mode !== "off" && (!imageDigest || !manifestSha256 || !modelVersion)) {
        throw new Error("Cloud reranking requires a reviewed imageDigest, rerankerManifestSha256 and rerankerModelVersion.");
    }
    return { imageDigest, mode, modelPath, manifestSha256, modelVersion };
}

module.exports = { readReleaseSettings };

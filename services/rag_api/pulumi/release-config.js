"use strict";

// Pure promotion validation. Existing stacks retain the data stack image and
// reranking off until an operator supplies a reviewed, immutable model image or
// a Cloud Storage release location that the service checks at startup, and
// whose reload an allow-listed service account can request, for gated weights.
const SERVICE_ACCOUNT_EMAIL = /^[a-z0-9-]+@[a-z0-9-]+\.iam\.gserviceaccount\.com$/;
const RELEASE_URI = /^gs:\/\/([a-z0-9][a-z0-9_.-]{1,61}[a-z0-9])(\/[A-Za-z0-9_.=/-]+)?$/;

function readReleaseLocation(config) {
    const releaseUri = config.get("rerankerReleaseUri");
    if (!releaseUri) return { releaseUri: undefined, releaseBucket: undefined, releasePrefix: undefined };
    const match = RELEASE_URI.exec(releaseUri);
    const prefix = match && match[2] ? match[2].slice(1) : "";
    if (!match || releaseUri.endsWith("/") || (prefix && prefix.split("/").some((part) => ["", ".", ".."].includes(part)))) {
        throw new Error("rerankerReleaseUri must be gs://BUCKET or gs://BUCKET/PREFIX without a trailing slash or dot segments.");
    }
    return { releaseUri, releaseBucket: match[1], releasePrefix: prefix || undefined };
}

// Service accounts allowed to call POST /internal/reranker/refresh. The service
// enforces the allowlist; the reranker pipeline stack grants roles/run.invoker.
function readRefreshInvokers(config, releaseUri) {
    const invokers = config.getObject("rerankerRefreshInvokers");
    if (invokers === undefined || invokers === null) return undefined;
    if (!Array.isArray(invokers) || invokers.length === 0
        || !invokers.every((email) => typeof email === "string" && SERVICE_ACCOUNT_EMAIL.test(email))) {
        throw new Error("rerankerRefreshInvokers must be a non-empty list of service account emails (name@project.iam.gserviceaccount.com).");
    }
    if (!releaseUri) throw new Error("rerankerRefreshInvokers requires rerankerReleaseUri.");
    return invokers;
}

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
    const location = readReleaseLocation(config);
    if (mode === "off" && location.releaseUri) {
        throw new Error("rerankerReleaseUri requires rerankerMode shadow or active; the service ignores it when reranking is off.");
    }
    const bakedProvenance = Boolean(imageDigest && manifestSha256 && modelVersion);
    if (mode !== "off" && !bakedProvenance && !location.releaseUri) {
        throw new Error("Cloud reranking requires a reviewed imageDigest, rerankerManifestSha256 and rerankerModelVersion, or a rerankerReleaseUri.");
    }
    const refreshInvokers = readRefreshInvokers(config, location.releaseUri);
    return { imageDigest, mode, modelPath, manifestSha256, modelVersion, ...location, refreshInvokers };
}

module.exports = { readReleaseSettings };

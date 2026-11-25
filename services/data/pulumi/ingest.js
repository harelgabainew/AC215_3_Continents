"use strict";

// The Cloud Run job that builds the Chroma index: the same command and
// CHROMA_URL as the compose `ingest` service. Its image is the Dockerfile's
// `cloudrun` target, which bakes in the embedding model (google/embeddinggemma-2
// at a pinned revision) and runs Hugging Face offline, so the job downloads
// nothing and is not subject to Hugging Face rate limits. It embeds the pinned
// FRED catalog and writes it to Chroma. Ingestion is
// idempotent: a complete index is reused and a partial one resumes, so the job
// can be executed again safely. Pulumi never executes it; see `ingestCommand`
// in index.js.

const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const dockerBuild = require("@pulumi/docker-build");

function createIngest({ project, region, repoRoot, apis, registry, network, chromaUrl, settings }) {
    // ---- Image -----------------------------------------------------------------
    // The same image serves the RAG API (exported as `ragImage`); the job only
    // overrides the command. Target `cloudrun` is `runtime` plus the model files
    // (about 1.6 GB larger uncompressed); compose and CI keep `runtime`.
    const imageName = pulumi.interpolate`${registry.prefix}/rag`;
    // Registry build cache, a separate tag in the same repository. It lets a CI
    // runner (fresh each run, no local layer cache) reuse unchanged layers, above
    // all the ~1.6 GB model layer. Best-effort: a missing cache ref only means a
    // full build, and `ignoreError` keeps a failed export from failing the deploy,
    // so a laptop `pulumi up` behaves as before. `max` also caches the
    // intermediate stages; Artifact Registry needs the OCI image-manifest form.
    // The provider always builds with a docker-container buildx builder (it creates
    // one when the default is the plain `docker` driver), which can export cache.
    const cacheRef = pulumi.interpolate`${imageName}:buildcache`;
    const image = new dockerBuild.Image("rag-image", {
        context: { location: repoRoot },
        dockerfile: { location: path.join(repoRoot, "services", "rag_api", "Dockerfile") },
        target: "cloudrun",
        platforms: [dockerBuild.Platform.Linux_amd64],
        push: true,
        tags: [pulumi.interpolate`${imageName}:latest`],
        registries: registry.credentials,
        cacheFrom: [{ registry: { ref: cacheRef } }],
        cacheTo: [
            {
                registry: {
                    ref: cacheRef,
                    mode: dockerBuild.CacheMode.Max,
                    imageManifest: true,
                    ociMediaTypes: true,
                    ignoreError: true,
                },
            },
        ],
    });
    // Deploy by digest so every new image updates the job definition.
    const imageRef = pulumi.interpolate`${imageName}@${image.digest}`;

    // ---- Runtime identity --------------------------------------------------------
    // No project roles: the job calls no Google APIs. It only talks to Chroma over
    // the VPC; the model is in the image. Cloud Run writes its
    // stdout/stderr to Cloud Logging without a role on this account.
    const account = new gcp.serviceaccount.Account(
        "ingest-runtime",
        {
            project,
            accountId: "antagonist-ingest-run".slice(0, 30),
            displayName: "The Antagonist RAG ingest (Cloud Run job)",
        },
        { dependsOn: apis },
    );

    // ---- Cloud Run job -----------------------------------------------------------
    const job = new gcp.cloudrunv2.Job(
        "ingest",
        {
            project,
            name: settings.jobName,
            location: region,
            deletionProtection: false,
            template: {
                // One task: ingestion is a single sequential, resumable pass.
                taskCount: 1,
                parallelism: 1,
                template: {
                    serviceAccount: account.email,
                    timeout: settings.timeout,
                    // A retry resumes a partial index rather than starting over.
                    maxRetries: 1,
                    executionEnvironment: "EXECUTION_ENVIRONMENT_GEN2",
                    containers: [
                        {
                            image: imageRef,
                            // Replaces the image's uvicorn CMD (compose `command`).
                            commands: ["python"],
                            args: ["-m", "services.rag_api.ingest"],
                            resources: { limits: { cpu: settings.cpu, memory: settings.memory } },
                            envs: [
                                { name: "CHROMA_URL", value: chromaUrl },
                                { name: "LOG_LEVEL", value: settings.logLevel },
                                // No HF_HOME here: the image sets it to the baked
                                // cache (/app/hf-cache), and overriding it would
                                // break offline loading.
                            ],
                        },
                    ],
                    // Direct VPC egress with the client network tag is what lets the
                    // job through the Chroma firewall. PRIVATE_RANGES_ONLY sends only
                    // private-range traffic (Chroma) into the VPC; any public
                    // traffic keeps Cloud Run's normal internet path, so no Cloud
                    // NAT is needed. Hugging Face is not contacted at runtime.
                    vpcAccess: {
                        networkInterfaces: [
                            {
                                network: network.network.id,
                                subnetwork: network.subnetwork.id,
                                tags: [network.chromaClientTag],
                            },
                        ],
                        egress: "PRIVATE_RANGES_ONLY",
                    },
                },
            },
        },
        { dependsOn: apis },
    );

    return { job, imageRef, account, image };
}

module.exports = { createIngest };

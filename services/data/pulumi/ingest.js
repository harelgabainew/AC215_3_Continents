"use strict";

// The Cloud Run job that builds the Chroma index: the same image, command and
// CHROMA_URL as the compose `ingest` service. On start it downloads the public
// embedding model (google/embeddinggemma-2 at a pinned revision; no token),
// embeds the pinned FRED catalog and writes it to Chroma. Ingestion is
// idempotent: a complete index is reused and a partial one resumes, so the job
// can be executed again safely. Pulumi never executes it; see `ingestCommand`
// in index.js.

const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const dockerBuild = require("@pulumi/docker-build");

function createIngest({ project, region, repoRoot, apis, registry, network, chromaUrl, settings }) {
    // ---- Image -----------------------------------------------------------------
    // The same image will serve the RAG API later (compose `rag_api` uses it too);
    // the job only overrides the command.
    const imageName = pulumi.interpolate`${registry.prefix}/rag`;
    const image = new dockerBuild.Image("rag-image", {
        context: { location: repoRoot },
        dockerfile: { location: path.join(repoRoot, "services", "rag_api", "Dockerfile") },
        target: "runtime",
        platforms: [dockerBuild.Platform.Linux_amd64],
        push: true,
        tags: [pulumi.interpolate`${imageName}:latest`],
        registries: registry.credentials,
    });
    // Deploy by digest so every new image updates the job definition.
    const imageRef = pulumi.interpolate`${imageName}@${image.digest}`;

    // ---- Runtime identity --------------------------------------------------------
    // No project roles: the job calls no Google APIs. It only talks to Chroma over
    // the VPC and downloads the model from the internet. Cloud Run writes its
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
                                // Cloud Run's filesystem is in-memory and writable, so
                                // the model download counts against the memory limit
                                // alongside the float32 weights. Nothing persists
                                // between executions; each run downloads it again.
                                { name: "HF_HOME", value: "/tmp/huggingface" },
                            ],
                        },
                    ],
                    // Direct VPC egress with the client network tag is what lets the
                    // job through the Chroma firewall. PRIVATE_RANGES_ONLY sends only
                    // private-range traffic (Chroma) into the VPC and keeps the
                    // Hugging Face download on Cloud Run's normal internet path, so
                    // no Cloud NAT is needed.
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

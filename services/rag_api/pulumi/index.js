"use strict";

// Deploys services/rag_api (the RAG API) to Google Cloud Run as a private
// service that scales to zero, connected to the data stack's Chroma server.
//
// The image is the data stack's `ragImage`, the same build its ingest job runs.
// The Chroma collection name is derived from the catalog, chunking policy and
// embedding revision in that code, so the server and the index it reads must
// come from one build; otherwise /ready reports 503.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");
const region = gcpConfig.get("region") || "us-central1";

const config = new pulumi.Config();
// Fully qualified data stack name, e.g. `organization/antagonist-data/dev`.
const data = new pulumi.StackReference(config.require("dataStack"));
const serviceName = config.get("serviceName") || "antagonist-rag";
const minInstances = config.getNumber("minInstances") ?? 0;
const maxInstances = config.getNumber("maxInstances") ?? 2;
const cpu = config.get("cpu") || "2";
// Each cold start downloads the embedding model into the in-memory filesystem
// and loads float32 weights; the ingest job ran out of memory at 4Gi.
const memory = config.get("memory") || "8Gi";
// Embedding is CPU-bound; keep per-instance load low and let Cloud Run add instances.
const concurrency = config.getNumber("concurrency") ?? 10;
const requestTimeout = config.get("requestTimeout") || "120s";
// The trained reranker (artifacts/series-reranker-v1) is not in the image.
const rerankerMode = config.get("rerankerMode") || "off";
const logLevel = config.get("logLevel") || "INFO";

// ---- Required Google APIs -------------------------------------------------
const apis = ["run.googleapis.com", "iam.googleapis.com"].map(
    (service) =>
        new gcp.projects.Service(service.split(".")[0], {
            project,
            service,
            disableOnDestroy: false,
        }),
);

// ---- Runtime identity -----------------------------------------------------
// No project roles: the service calls no Google APIs. It reads Chroma over the
// VPC and downloads the model from Hugging Face.
const runtimeAccount = new gcp.serviceaccount.Account(
    "rag-runtime",
    {
        project,
        accountId: `${serviceName}-run`.slice(0, 30),
        displayName: "The Antagonist RAG API (Cloud Run runtime)",
    },
    { dependsOn: apis },
);

// ---- Cloud Run service ----------------------------------------------------
// The model loads in the FastAPI lifespan before uvicorn opens the port, so a
// TCP startup probe passes only once the model is loaded (up to 240 s here).
// No liveness probe on /ready: it returns 503 while the index is incomplete,
// which should not restart instances.
const service = new gcp.cloudrunv2.Service(
    "rag",
    {
        project,
        name: serviceName,
        location: region,
        ingress: "INGRESS_TRAFFIC_ALL",
        deletionProtection: false,
        template: {
            serviceAccount: runtimeAccount.email,
            timeout: requestTimeout,
            maxInstanceRequestConcurrency: concurrency,
            executionEnvironment: "EXECUTION_ENVIRONMENT_GEN2",
            scaling: { minInstanceCount: minInstances, maxInstanceCount: maxInstances },
            // Direct VPC egress with the data stack's client tag is what the
            // Chroma VM firewall admits. PRIVATE_RANGES_ONLY keeps the Hugging Face
            // download on Cloud Run's normal internet path, so no Cloud NAT.
            vpcAccess: {
                networkInterfaces: [
                    {
                        network: data.requireOutput("network"),
                        subnetwork: data.requireOutput("subnetwork"),
                        tags: [data.requireOutput("chromaClientTag")],
                    },
                ],
                egress: "PRIVATE_RANGES_ONLY",
            },
            containers: [
                {
                    image: data.requireOutput("ragImage"),
                    ports: { containerPort: 8001 },
                    resources: {
                        limits: { cpu, memory },
                        // Extra CPU while the model loads shortens cold starts.
                        startupCpuBoost: true,
                    },
                    envs: [
                        { name: "CHROMA_URL", value: data.requireOutput("chromaUrl") },
                        { name: "RERANKER_MODE", value: rerankerMode },
                        { name: "HF_HOME", value: "/tmp/huggingface" },
                        { name: "LOG_LEVEL", value: logLevel },
                    ],
                    startupProbe: {
                        tcpSocket: { port: 8001 },
                        initialDelaySeconds: 0,
                        periodSeconds: 10,
                        timeoutSeconds: 5,
                        failureThreshold: 24,
                    },
                },
            ],
        },
    },
    { dependsOn: apis },
);

// Invocation access: none granted here. The API stack is to add a
// non-authoritative ServiceIamMember (roles/run.invoker) for its runtime
// account, as it does for ERE. Do not add a ServiceIamPolicy/ServiceIamBinding
// here; it would remove that grant.

exports.url = service.uri;
exports.serviceName = service.name;
exports.region = region;
exports.project = project;
exports.serviceAccount = runtimeAccount.email;
exports.image = data.requireOutput("ragImage");
exports.chromaUrl = data.requireOutput("chromaUrl");

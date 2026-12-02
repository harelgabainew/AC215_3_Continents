"use strict";

// Deploys services/rag_api (the RAG API) to Google Cloud Run as a private
// service that scales to zero, connected to the data stack's Chroma server.
//
// By default the image is the data stack's `ragImage`, the build its ingest job runs:
// the Dockerfile's `cloudrun` target, with the embedding model baked in and
// Hugging Face offline, so instances never download it.
// The Chroma collection name is derived from the catalog, chunking policy and
// embedding revision in that code, so the server and the index it reads must
// have matching identities; otherwise /ready reports 503. A reviewed imageDigest
// can promote the same catalog/encoder with a bundled reranker independently.
// An optional rerankerReleaseUri lets the service load gated reranker weights
// from a Cloud Storage release pointer without an image rebuild. Every new
// instance checks <uri>/current.json once at startup, synchronously, before the
// port opens. After publishing, the reranker pipeline starts a new revision (it
// sets the template label `reranker-publish`, see the service below), so the new
// revision serves the new release.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const { readReleaseSettings } = require("./release-config");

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
// The float32 weights load into memory; the model files are in the image, not
// the in-memory filesystem. The ingest job ran out of memory at 4Gi when it
// still downloaded the files there; less than 8Gi likely works now (measure first).
// A configured reranker release is the exception: its files stay in /tmp.
const memory = config.get("memory") || "8Gi";
// Embedding is CPU-bound; keep per-instance load low and let Cloud Run add instances.
const concurrency = config.getNumber("concurrency") ?? 10;
const requestTimeout = config.get("requestTimeout") || "120s";
// A model-bearing serving image can be promoted without changing the existing
// data/ingest stack or re-running ingestion. Its embedding/catalog must match.
const release = readReleaseSettings(config, { project, region });
const imageRef = release.imageDigest || data.requireOutput("ragImage");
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
// No project roles. It reads Chroma over the VPC and the embedding model is in
// the image. Without rerankerReleaseUri it calls no Google APIs; with it, the
// only grant is read access to that release bucket (below).
const runtimeAccount = new gcp.serviceaccount.Account(
    "rag-runtime",
    {
        project,
        accountId: `${serviceName}-run`.slice(0, 30),
        displayName: "The Antagonist RAG API (Cloud Run runtime)",
    },
    { dependsOn: apis },
);

// ---- Reranker release bucket (optional) ------------------------------------
// The pipeline owns the bucket; this stack only lets the runtime account read
// the release pointer and files. Non-authoritative, so other bindings on the
// bucket are kept. With a prefix, an IAM condition limits reads to objects
// under it (IAM conditions need uniform bucket-level access on that bucket).
// The service reads named objects only and never lists the bucket.
const releaseReader = release.releaseUri
    ? new gcp.storage.BucketIAMMember("rag-reranker-release-reader", {
        bucket: release.releaseBucket,
        role: "roles/storage.objectViewer",
        member: pulumi.interpolate`serviceAccount:${runtimeAccount.email}`,
        ...(release.releasePrefix ? { condition: {
            title: "reranker-release-prefix",
            description: "Read reranker releases under the configured prefix only",
            expression: `resource.name.startsWith("projects/_/buckets/${release.releaseBucket}/objects/${release.releasePrefix}/")`,
        } } : {}),
    })
    : undefined;

// ---- Cloud Run service ----------------------------------------------------
// The model loads from the image in the FastAPI lifespan before uvicorn opens
// the port, so a TCP startup probe passes only once it is loaded (up to 240 s
// here). A cold start is image start plus model load; nothing is downloaded
// before the port opens, except a configured reranker release: its
// <uri>/current.json check runs synchronously before the port opens and adds to
// the cold start (30 s per socket operation and no new read after 60 s, which
// is not a hard bound against a trickling server, plus the local model load).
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
            // Chroma VM firewall admits. PRIVATE_RANGES_ONLY keeps any public
            // traffic on Cloud Run's normal internet path, so no Cloud NAT.
            // Hugging Face is not contacted at runtime.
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
                    image: imageRef,
                    ports: { containerPort: 8001 },
                    resources: {
                        limits: { cpu, memory },
                        // Extra CPU while the model loads shortens cold starts.
                        startupCpuBoost: true,
                    },
                    envs: [
                        { name: "CHROMA_URL", value: data.requireOutput("chromaUrl") },
                        { name: "RERANKER_MODE", value: release.mode },
                        ...(release.mode !== "off" ? [{ name: "RERANKER_MODEL_PATH", value: release.modelPath }] : []),
                        // The service checks <uri>/current.json once at startup, before
                        // the port opens; the image's model (if any) is the fallback.
                        ...(release.releaseUri ? [{ name: "RERANKER_RELEASE_URI", value: release.releaseUri }] : []),
                        // No HF_HOME: the image sets it to the baked model cache
                        // (/app/hf-cache); overriding it would break offline loading.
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
    {
        // The grant exists before a revision's startup check reads the release pointer.
        dependsOn: releaseReader ? [...apis, releaseReader] : apis,
        // The reranker pipeline sets the template label `reranker-publish` to start a
        // new revision after it publishes a release. Ignoring it keeps `pulumi
        // refresh`/`preview` from planning to remove it, which would only start
        // another revision that loads the same current.json.
        ignoreChanges: ['template.labels["reranker-publish"]'],
    },
);

// Invocation access: none granted here. The API stack is to add a
// non-authoritative ServiceIamMember (roles/run.invoker) for its runtime
// account, as it does for ERE. Do not add a ServiceIamPolicy/ServiceIamBinding
// here; it would remove that grant. The reranker pipeline stack likewise adds
// non-authoritative ServiceIamMember grants on this service (roles/run.developer,
// to set the label, and roles/run.invoker, to call /ready) and
// roles/iam.serviceAccountUser on this stack's runtime service account, because
// writing a new revision acts as that account. Do not set template.revision (a
// fixed name would collide with pipeline-created revisions) or add a traffic
// block (the default sends 100% to the latest ready revision).

exports.url = service.uri;
exports.serviceName = service.name;
exports.region = region;
exports.project = project;
exports.serviceAccount = runtimeAccount.email;
exports.image = imageRef;
exports.rerankerMode = release.mode;
exports.rerankerModelVersion = release.modelVersion || "unrecorded";
exports.rerankerManifestSha256 = release.manifestSha256 || "unrecorded";
exports.rerankerReleaseUri = release.releaseUri || "unset";
exports.chromaUrl = data.requireOutput("chromaUrl");

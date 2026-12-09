"use strict";

// Google Cloud infrastructure for the RAG data layer, in one stack:
//   - network.js: a private VPC, subnet and firewall. Chroma has no
//     authentication, so the firewall is its access boundary: only workloads
//     carrying the `chromaClientTag` network tag can reach port 8000.
//   - chroma.js: the Chroma server (same image as compose.yaml) on a small
//     Compute Engine VM with no external IP and a persistent data disk.
//   - ingest.js: a Cloud Run job that runs what the compose `ingest` service
//     runs (`python -m services.rag_api.ingest`) against that server.
// The API stack (services/api/pulumi) reads this stack's outputs and joins the
// same subnet with the client tag (Direct VPC egress).

const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const { createNetwork } = require("./network");
const { createChroma } = require("./chroma");
const { createIngest } = require("./ingest");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");
const region = gcpConfig.get("region") || "us-central1";

const config = new pulumi.Config();
const repoRoot = path.resolve(__dirname, "..", "..", "..");

const DEFAULT_NETWORK_NAME = "antagonist-data";
const networkName = config.get("networkName") || DEFAULT_NETWORK_NAME;

const settings = {
    network: {
        networkName,
        // Cloud Run Direct VPC egress takes addresses from this range too; /24
        // leaves room for the VM plus the job and API instances.
        subnetCidr: config.get("subnetCidr") || "10.20.0.0/24",
        // Tag on the Chroma VM; firewall target.
        chromaTag: config.get("chromaTag") || "chroma-server",
        // Tag that Cloud Run workloads must carry to reach Chroma.
        chromaClientTag: config.get("chromaClientTag") || "chroma-client",
        chromaPort: 8000,
        // SSH through IAP only, for debugging; off by default.
        allowIapSsh: config.getBoolean("allowIapSsh") ?? false,
    },
    chroma: {
        // Keep in step with compose.yaml and chromadb in services/rag_api/pyproject.toml.
        chromaImage: config.get("chromaImage") || "chromadb/chroma:1.5.9",
        // e2-micro and up to 30 GB of pd-standard fall within Compute Engine's
        // free tier in us-central1 (one VM per billing account).
        machineType: config.get("machineType") || "e2-micro",
        diskType: config.get("diskType") || "pd-standard",
        zone: config.get("zone") || `${region}-a`,
        diskSizeGb: config.getNumber("diskSizeGb") ?? 10,
        internalIp: config.get("chromaInternalIp") || "10.20.0.10",
        // Address names are unique per region, and moving to another network
        // replaces the address. A distinct name for a non-default network lets the
        // new address exist beside the old one until the old network is deleted.
        addressName: networkName === DEFAULT_NETWORK_NAME ? "chroma" : `${networkName}-chroma`,
    },
    ingest: {
        jobName: config.get("ingestJobName") || "antagonist-ingest",
        // The embedding model is loaded in float32 on CPU. 4Gi was exceeded on the
        // first batch (2026-11-10), when the downloaded model files also sat in
        // Cloud Run's in-memory filesystem; they are now in the image, so less
        // may do (measure first). 8Gi is the most Cloud Run allows with 2 vCPU.
        cpu: config.get("ingestCpu") || "2",
        memory: config.get("ingestMemory") || "8Gi",
        timeout: config.get("ingestTimeout") || "3600s",
        logLevel: config.get("logLevel") || "INFO",
    },
};

// ---- Required Google APIs ----------------------------------------------------
const apis = [
    "compute.googleapis.com",
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "iam.googleapis.com",
].map(
    (service) =>
        new gcp.projects.Service(service.split(".")[0], {
            project,
            service,
            disableOnDestroy: false,
        }),
);

// ---- Image repositories --------------------------------------------------------
// `antagonist-data` holds the RAG image built from this repository. Separate from
// the API stack's `antagonist` and the ERE stack's `antagonist-ere` (one owner each).
const registryServer = `${region}-docker.pkg.dev`;
const repository = new gcp.artifactregistry.Repository(
    "images",
    {
        project,
        location: region,
        repositoryId: config.get("repositoryId") || "antagonist-data",
        format: "DOCKER",
        description: "The Antagonist data-layer container images",
    },
    { dependsOn: apis },
);
const registry = {
    server: registryServer,
    repository,
    prefix: pulumi.interpolate`${registryServer}/${project}/${repository.repositoryId}`,
    // Built with BuildKit (buildx); requires a running Docker daemon.
    credentials: [
        {
            address: registryServer,
            username: "oauth2accesstoken",
            password: pulumi.secret(gcp.organizations.getClientConfigOutput().accessToken),
        },
    ],
};

// ---- Resources -----------------------------------------------------------------
const network = createNetwork({ project, region, apis, settings: settings.network });
const chroma = createChroma({ project, region, apis, network, registryServer, settings: settings.chroma });
const ingest = createIngest({
    project,
    region,
    repoRoot,
    apis,
    registry,
    network,
    chromaUrl: chroma.url,
    settings: settings.ingest,
});

// ---- Outputs -------------------------------------------------------------------
// Read by the API stack (dataStack): chromaUrl, network, subnetwork, chromaClientTag, region, project.
exports.project = project;
exports.region = region;
exports.chromaUrl = chroma.url;
exports.network = network.network.id;
exports.subnetwork = network.subnetwork.id;
exports.chromaClientTag = settings.network.chromaClientTag;
exports.chromaInstance = chroma.instance.name;
exports.chromaZone = chroma.instance.zone;
exports.chromaImage = chroma.imageRef;
exports.ragImage = ingest.imageRef;
exports.ingestJob = ingest.job.name;
exports.ingestServiceAccount = ingest.account.email;
// Ingestion is idempotent: a complete index is reused, a partial one resumes.
exports.ingestCommand = pulumi.interpolate`gcloud run jobs execute ${ingest.job.name} --region ${region} --project ${project} --wait`;

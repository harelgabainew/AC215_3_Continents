"use strict";

// Google Cloud infrastructure for the reranker training comparison, mirroring
// services/ere/pulumi: configuration and wiring here, the Vertex AI pipeline
// resources in pipeline.js (../vertexpipeline). The pipeline's publish step
// writes gated models to the releases bucket this stack creates and, with
// ragStack set, starts a new RAG Cloud Run revision that loads them. The RAG
// stack opts in with rerankerReleaseUri = releasesRoot.

const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const { createPipeline } = require("./pipeline");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");
const region = gcpConfig.get("region") || "us-central1";

const config = new pulumi.Config();
const repoRoot = path.resolve(__dirname, "..", "..", "..", "..");

const settings = {
    bucketName: config.get("bucketName") || `${project}-reranker-vertex-ai`,
    // W&B API key: `pulumi config set --secret wandbApiKey <key>`.
    wandbApiKey: config.requireSecret("wandbApiKey"),
    // smoke: four training queries per run (plumbing only); full: the real comparison.
    runKind: config.get("runKind") || "smoke",
    // Cron for the Cloud Scheduler trigger: 06:00 UTC on the 1st of every month.
    schedule: config.get("schedule") || "0 6 1 * *",
    timeZone: config.get("timeZone") || "Etc/UTC",
    // Paused unless a stack sets `paused: false` (the dev stack does, so the
    // monthly schedule runs); a paused job runs only on demand (see runCommand).
    paused: config.getBoolean("paused") ?? true,
    // Bucket the RAG service reads releases from.
    releasesBucketName: config.get("releasesBucketName") || `${project}-reranker-releases`,
    // Minimum absolute improvement over the frozen, untrained baseline.
    minMrrGain: config.getNumber("minMrrGain") ?? 0.02,
    // Optional fully qualified RAG stack (services/rag_api/pulumi), e.g.
    // `organization/antagonist-rag/dev`. Set: publish rolls that service onto each release.
    ragStack: config.get("ragStack"),
};
if (!["smoke", "full"].includes(settings.runKind)) {
    throw new pulumi.RunError(`runKind must be smoke or full; got ${JSON.stringify(settings.runKind)}.`);
}
if (!(Number.isFinite(settings.minMrrGain) && settings.minMrrGain >= 0.02 && settings.minMrrGain <= 1)) {
    throw new pulumi.RunError("minMrrGain must be between 0.02 and 1.");
}


// ---- Required Google APIs ----------------------------------------------------
const apis = [
    "aiplatform.googleapis.com",
    "artifactregistry.googleapis.com",
    "storage.googleapis.com",
    "secretmanager.googleapis.com",
    "cloudscheduler.googleapis.com",
    "iam.googleapis.com",
].map(
    (service) =>
        new gcp.projects.Service(service.split(".")[0], {
            project,
            service,
            disableOnDestroy: false,
        }),
);

// ---- Image repository ----------------------------------------------------------
// Holds the CPU and CUDA training images; separate from the service stacks'
// repositories (one resource, one owner).
const repository = new gcp.artifactregistry.Repository(
    "images",
    {
        project,
        location: region,
        repositoryId: config.get("repositoryId") || "reranker-vertex-ai",
        format: "DOCKER",
        description: "Reranker training images (experiments/pam/reranker-vertex-ai)",
    },
    { dependsOn: apis },
);
const registryServer = `${region}-docker.pkg.dev`;
const registry = {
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

// ---- RAG service the publish step rolls onto each release ------------------------
// Same pattern as the API stack: read the RAG stack's outputs; pipeline.js adds
// non-authoritative grants for this stack's pipeline account.
const rag = settings.ragStack ? new pulumi.StackReference(settings.ragStack) : null;
const ragService = rag && {
    url: rag.requireOutput("url"),
    project: rag.requireOutput("project"),
    region: rag.requireOutput("region"),
    serviceName: rag.requireOutput("serviceName"),
    runtimeAccount: rag.requireOutput("serviceAccount"),
    image: rag.requireOutput("image"),
};
if (ragService) {
    ragService.resourceName = pulumi.interpolate`projects/${ragService.project}/locations/${ragService.region}/services/${ragService.serviceName}`;
}

// ---- Pipeline ------------------------------------------------------------------
const pipeline = createPipeline({ project, region, repoRoot, apis, registry, settings, ragService });

// ---- Outputs -------------------------------------------------------------------
exports.project = project;
exports.region = region;
exports.bucket = pipeline.bucket.name;
exports.runsRoot = pipeline.runsRoot;
exports.pipelineRoot = pipeline.pipelineRoot;
exports.pipelineSpecUri = pipeline.specUri;
exports.cpuImage = pipeline.cpuImageRef;
exports.gpuImage = pipeline.gpuImageRef;
exports.pipelineServiceAccount = pipeline.account.email;
exports.wandbSecret = pipeline.wandbSecretVersion;
exports.runKind = settings.runKind;
exports.schedulerJob = pipeline.schedulerJob.name;
// Set this as rerankerReleaseUri in services/rag_api/pulumi to let the RAG service load releases.
exports.releasesRoot = pipeline.releasesRoot;
// The service the publish step rolls onto each release ("unset": publish only).
exports.ragService = ragService ? ragService.resourceName : "unset";
exports.schedule = settings.paused ? "paused (on demand only)" : `${settings.schedule} ${settings.timeZone}`;
// On-demand run. Cloud Scheduler refuses RunJob on a paused job
// (FAILED_PRECONDITION), so for a paused job the command resumes, runs, waits for
// dispatch and pauses again; an active (scheduled) job is only run, never paused.
const runJob = pulumi.interpolate`gcloud scheduler jobs run ${pipeline.schedulerJob.name} --location ${region} --project ${project}`;
exports.runCommand = settings.paused
    ? pulumi.interpolate`gcloud scheduler jobs resume ${pipeline.schedulerJob.name} --location ${region} --project ${project} && ${runJob} && sleep 15 && gcloud scheduler jobs pause ${pipeline.schedulerJob.name} --location ${region} --project ${project}`
    : runJob;

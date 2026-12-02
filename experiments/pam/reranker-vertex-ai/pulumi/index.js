"use strict";

// Google Cloud infrastructure for the reranker training comparison, mirroring
// services/ere/pulumi: configuration and wiring here, the Vertex AI pipeline
// resources in pipeline.js (../vertexpipeline). The pipeline's deploy step
// serves gated models from the Vertex AI endpoint this stack creates. Nothing
// here changes the RAG service's bundled reranker or any other serving stack.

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
    schedule: config.get("schedule") || "0 6 1 * *",
    timeZone: config.get("timeZone") || "Etc/UTC",
    // Paused by default: runs start only on demand (see runCommand).
    paused: config.getBoolean("paused") ?? true,
    // Production endpoint ID: numeric, no leading zeros, at most 9 digits.
    endpointId: config.get("endpointId") || "202612011",
    // Gate: every run's MRR@5 gain must be strictly greater than this.
    minMrrGain: config.getNumber("minMrrGain") ?? 0,
    // Serving machines for the deployed model; minReplicas run continuously.
    machineType: config.get("machineType") || "n1-standard-2",
    minReplicas: config.getNumber("minReplicas") ?? 1,
    maxReplicas: config.getNumber("maxReplicas") ?? 2,
    // IAM members allowed to call predict on the endpoint, e.g. "serviceAccount:api@p.iam.gserviceaccount.com".
    predictMembers: config.getObject("predictMembers") || [],
};
if (!["smoke", "full"].includes(settings.runKind)) {
    throw new pulumi.RunError(`runKind must be smoke or full; got ${JSON.stringify(settings.runKind)}.`);
}
if (!/^[1-9][0-9]{0,8}$/.test(settings.endpointId)) {
    throw new pulumi.RunError(`endpointId must be 1-9 digits with no leading zero; got ${JSON.stringify(settings.endpointId)}.`);
}
if (!(Number.isFinite(settings.minMrrGain) && settings.minMrrGain >= 0)) {
    throw new pulumi.RunError("minMrrGain must be a number of at least 0.");
}
if (!(Number.isInteger(settings.minReplicas) && Number.isInteger(settings.maxReplicas)
    && settings.minReplicas >= 1 && settings.minReplicas <= settings.maxReplicas && settings.maxReplicas <= 10)) {
    throw new pulumi.RunError("Replicas must be integers with 1 <= minReplicas <= maxReplicas <= 10.");
}
if (!Array.isArray(settings.predictMembers) || !settings.predictMembers.every((m) => typeof m === "string")) {
    throw new pulumi.RunError("predictMembers must be a list of IAM member strings.");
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

// ---- Pipeline ------------------------------------------------------------------
const pipeline = createPipeline({ project, region, repoRoot, apis, registry, settings });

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
exports.endpoint = pipeline.endpointName;
exports.predictUrl = pulumi.interpolate`https://${region}-aiplatform.googleapis.com/v1/${pipeline.endpointName}:predict`;
exports.servingServiceAccount = pipeline.servingAccount.email;
// Cloud Scheduler refuses RunJob on a paused job (FAILED_PRECONDITION), so the
// on-demand command resumes, runs, waits for dispatch and pauses again.
exports.runCommand = pulumi.interpolate`gcloud scheduler jobs resume ${pipeline.schedulerJob.name} --location ${region} --project ${project} && gcloud scheduler jobs run ${pipeline.schedulerJob.name} --location ${region} --project ${project} && sleep 15 && gcloud scheduler jobs pause ${pipeline.schedulerJob.name} --location ${region} --project ${project}`;

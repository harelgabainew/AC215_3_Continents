"use strict";

// All Google Cloud infrastructure for ERE in one stack:
//   - pipeline.js: the Vertex AI pipeline that produces report bundles in a
//     private Cloud Storage bucket (services/ere/vertexpipeline);
//   - service.js: the private ERE Cloud Run service that serves one promoted
//     bundle (services/ere).
// The API stack (services/api/pulumi) reads this stack's service outputs and
// grants only the API runtime account roles/run.invoker on the service.

const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const { createPipeline } = require("./pipeline");
const { createService } = require("./service");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");
const region = gcpConfig.get("region") || "us-central1";

const config = new pulumi.Config();
const repoRoot = path.resolve(__dirname, "..", "..", "..");

const pipelineSettings = {
    bucketName: config.get("bucketName") || `${project}-ere-bundles`,
    // Existing secret holding FRED_API_KEY; the API stack creates it as
    // `${serviceName}-fred-api-key` = `antagonist-api-fred-api-key`.
    fredSecretId: config.get("fredSecretId") || "antagonist-api-fred-api-key",
    // Optional: store a key in a stack-owned secret instead of reusing the API's.
    fredApiKey: config.getSecret("fredApiKey"),
    vintage: config.get("vintage") || "2026-11-05",
    schedule: config.get("schedule") || "0 6 1 * *",
    timeZone: config.get("timeZone") || "Etc/UTC",
    // Paused by default: runs start only on demand (`gcloud scheduler jobs run`).
    paused: config.getBoolean("paused") ?? true,
};

const serviceSettings = {
    serviceName: config.get("serviceName") || "antagonist-ere",
    minInstances: config.getNumber("minInstances") ?? 0,
    maxInstances: config.getNumber("maxInstances") ?? 2,
    cpu: config.get("cpu") || "1",
    memory: config.get("memory") || "512Mi",
    // The API's ERE budget defaults to ten seconds (ereTimeoutSeconds on the API
    // stack raises it); keep this above that value.
    requestTimeout: config.get("requestTimeout") || "30s",
    logLevel: config.get("logLevel") || "INFO",
    onDemand: config.getBoolean("onDemand") ?? false,
    modelContext: config.getBoolean("modelContext") ?? false,
    // Optional on-demand FRED acquisition limit in seconds; unset keeps 8.
    // Keep it below the API stack's ereTimeoutSeconds.
    acquisitionTimeoutSeconds: config.getNumber("acquisitionTimeoutSeconds"),
};
if (serviceSettings.modelContext && !serviceSettings.onDemand) throw new pulumi.RunError("modelContext requires onDemand for FRED access.");
if (serviceSettings.acquisitionTimeoutSeconds !== undefined) {
    const seconds = serviceSettings.acquisitionTimeoutSeconds;
    if (!(seconds > 0 && seconds <= 110)) {
        throw new pulumi.RunError("acquisitionTimeoutSeconds must be greater than 0 and at most 110.");
    }
    if (!serviceSettings.onDemand) {
        throw new pulumi.RunError("acquisitionTimeoutSeconds requires onDemand.");
    }
}

// ---- Which bundle the service serves ----------------------------------------
// bundleRun: a pipeline job name whose selection/ directory in this stack's
//   bucket is mounted read-only. Setting it is the promotion step; setting the
//   previous value back is the rollback.
// bundlePath: a local bundle directory baked into the image instead.
// Neither: only the pipeline infrastructure is deployed (first deploy).
const bundleRun = config.get("bundleRun");
const bundlePath = config.get("bundlePath");
if (bundleRun && bundlePath) {
    throw new pulumi.RunError("Set either bundleRun or bundlePath, not both.");
}
if (bundleRun && !/^[a-z0-9][a-z0-9-]{0,127}$/.test(bundleRun)) {
    throw new pulumi.RunError(
        `bundleRun must be a Vertex pipeline job name such as ere-bundle-20261108120000; got ${JSON.stringify(bundleRun)}.`,
    );
}

// ---- Required Google APIs ----------------------------------------------------
const apis = [
    "run.googleapis.com",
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

// ---- Shared image repository -------------------------------------------------
// Holds the `ere` service and `ere-pipeline` images; separate from the API
// stack's `antagonist` repository (one resource, one owner).
const repository = new gcp.artifactregistry.Repository(
    "images",
    {
        project,
        location: region,
        repositoryId: config.get("repositoryId") || "antagonist-ere",
        format: "DOCKER",
        description: "The Antagonist ERE container images",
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
const pipeline = createPipeline({ project, region, repoRoot, apis, registry, settings: pipelineSettings });

// ---- Service -------------------------------------------------------------------
let bundle = null;
if (bundleRun) {
    bundle = { kind: "gcs", bucket: pipeline.bucket.name, prefix: `ere/runs/${bundleRun}/selection` };
} else if (bundlePath) {
    bundle = { kind: "local", path: path.resolve(repoRoot, bundlePath) };
}
const ere = bundle
    ? createService({ project, region, repoRoot, apis, registry, bundle, settings: serviceSettings, fredSecret: pipeline.fredSecret })
    : null;

// ---- Outputs -------------------------------------------------------------------
exports.project = project;
exports.region = region;
// Pipeline
exports.bucket = pipeline.bucket.name;
exports.bundleRoot = pipeline.bundleRoot;
exports.pipelineRoot = pipeline.pipelineRoot;
exports.pipelineSpecUri = pipeline.specUri;
exports.pipelineImage = pipeline.imageRef;
exports.pipelineServiceAccount = pipeline.account.email;
exports.fredSecret = pipeline.fredSecretVersion;
exports.schedulerJob = pipeline.schedulerJob.name;
// Cloud Scheduler refuses RunJob on a paused job (FAILED_PRECONDITION), so the
// on-demand command resumes, runs, waits for dispatch and pauses again.
exports.runCommand = pulumi.interpolate`gcloud scheduler jobs resume ${pipeline.schedulerJob.name} --location ${region} --project ${project} && gcloud scheduler jobs run ${pipeline.schedulerJob.name} --location ${region} --project ${project} && sleep 15 && gcloud scheduler jobs pause ${pipeline.schedulerJob.name} --location ${region} --project ${project}`;
// Service (read by the API stack: url, serviceName, region, project). Absent
// until a bundle is promoted, so the API stack fails clearly instead of
// pointing at a service that does not exist.
if (ere) {
    exports.url = ere.service.uri;
    exports.serviceName = ere.service.name;
    exports.image = ere.imageRef;
    exports.serviceAccount = ere.account.email;
    exports.onDemandEnabled = serviceSettings.onDemand;
    exports.modelContextEnabled = serviceSettings.modelContext;
    exports.bundleSource = bundleRun ? pulumi.interpolate`gs://${pipeline.bucket.name}/${bundle.prefix}` : bundle.path;
}

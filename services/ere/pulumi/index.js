"use strict";

// Google Cloud infrastructure for the private ERE Cloud Run service
// (services/ere), which fits each request on demand from fresh FRED data.
// The API stack (services/api/pulumi) reads this stack's outputs and grants
// only the API runtime account roles/run.invoker on the service.

const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const { createService } = require("./service");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");
const region = gcpConfig.get("region") || "us-central1";

const config = new pulumi.Config();
const repoRoot = path.resolve(__dirname, "..", "..", "..");

const settings = {
    serviceName: config.get("serviceName") || "antagonist-ere",
    minInstances: config.getNumber("minInstances") ?? 0,
    maxInstances: config.getNumber("maxInstances") ?? 2,
    cpu: config.get("cpu") || "1",
    memory: config.get("memory") || "512Mi",
    // The API's ERE budget defaults to ten seconds (ereTimeoutSeconds on the API
    // stack raises it); keep this above that value.
    requestTimeout: config.get("requestTimeout") || "30s",
    logLevel: config.get("logLevel") || "INFO",
    // Existing secret holding FRED_API_KEY; the API stack creates it as
    // `${serviceName}-fred-api-key` = `antagonist-api-fred-api-key`.
    fredSecretId: config.get("fredSecretId") || "antagonist-api-fred-api-key",
    // Optional FRED acquisition limit in seconds; unset keeps 8.
    // Keep it below the API stack's ereTimeoutSeconds.
    acquisitionTimeoutSeconds: config.getNumber("acquisitionTimeoutSeconds"),
};
if (settings.acquisitionTimeoutSeconds !== undefined) {
    const seconds = settings.acquisitionTimeoutSeconds;
    if (!(seconds > 0 && seconds <= 110)) {
        throw new pulumi.RunError("acquisitionTimeoutSeconds must be greater than 0 and at most 110.");
    }
}

// ---- Required Google APIs ----------------------------------------------------
const apis = [
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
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
// Separate from the API stack's `antagonist` repository (one resource, one owner).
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

// ---- Service -------------------------------------------------------------------
const ere = createService({ project, region, repoRoot, apis, registry, settings });

// ---- Outputs (the API stack reads url, serviceName, region and project) ----------
exports.project = project;
exports.region = region;
exports.url = ere.service.uri;
exports.serviceName = ere.service.name;
exports.image = ere.imageRef;
exports.serviceAccount = ere.account.email;

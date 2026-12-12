"use strict";

// Deploys services/api (the analysis API) to Google Cloud Run.
// Builds services/api/Dockerfile (target: runtime) from the repository root,
// pushes it to Artifact Registry, stores the provider keys in Secret Manager
// and runs the image under a dedicated service account.

const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const dockerBuild = require("@pulumi/docker-build");
const { readDiscussionSettings, imageDigest } = require("./discussion-config");
const { createDiscussion } = require("./discussion");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");
const region = gcpConfig.get("region") || "us-central1";

const config = new pulumi.Config();
const serviceName = config.get("serviceName") || "antagonist-api";
const repositoryId = config.get("repositoryId") || "antagonist";
// The API calls the RAG service over HTTP. Set exactly one of:
//   ragStack: the RAG stack's fully qualified name (services/rag_api/pulumi),
//     e.g. `organization/antagonist-rag/dev`. RAG is private; this stack grants
//     only the API runtime account roles/run.invoker on it.
//   ragApiUrl: any other RAG API URL reachable from Cloud Run.
const ragStackName = config.get("ragStack");
const ragApiUrl = config.get("ragApiUrl");
if (!ragStackName === !ragApiUrl) {
    throw new pulumi.RunError("Set exactly one of ragStack or ragApiUrl.");
}
// Optional ERE statistical-context service, deployed by services/ere/pulumi as a
// private Cloud Run service. Set to that stack's fully qualified name, e.g.
// `organization/antagonist-ere/dev`. Leave unset to deploy without ERE.
const ereStackName = config.get("ereStack");
const ereModelContext = config.getBoolean("ereModelContext") ?? false;
if (ereModelContext && !ereStackName) throw new pulumi.RunError("ereModelContext requires ereStack.");
const ereOnDemand = config.getBoolean("ereOnDemand") ?? false;
if (ereOnDemand && !ereStackName) {
    throw new pulumi.RunError("ereOnDemand requires ereStack.");
}
// Optional ERE wait (seconds) for the API and Discussion worker; unset keeps the
// application's 10-second default. Cloud Run cold starts and fresh FRED fetches
// can need more. Keep the ERE stack's requestTimeout above this value.
const ereTimeoutSeconds = config.getNumber("ereTimeoutSeconds");
if (ereTimeoutSeconds !== undefined && !(ereTimeoutSeconds > 0 && ereTimeoutSeconds <= 120)) {
    throw new pulumi.RunError("ereTimeoutSeconds must be greater than 0 and at most 120.");
}
if (ereTimeoutSeconds !== undefined && !ereStackName) {
    throw new pulumi.RunError("ereTimeoutSeconds requires ereStack.");
}
// Optional private Chroma server, deployed by services/data/pulumi. Set to that
// stack's fully qualified name, e.g. `organization/antagonist-data/dev`. Leave
// unset to deploy without VPC access or CHROMA_URL.
const dataStackName = config.get("dataStack");
// Optional Firebase sign-in, deployed by services/auth/pulumi. Set to that
// stack's fully qualified name, e.g. `organization/antagonist-auth/dev`. The API
// then requires a Firebase ID token from an allowlisted Google account on every
// route except /api/v1/health. Leave unset to deploy without sign-in.
const authStackName = config.get("authStack");
// Optional browser origins allowed to call the API directly, as a list, e.g.
// `["https://app.example.com"]`. Sets CORS_ALLOWED_ORIGINS.
// Default ["*"]: any origin. Access is controlled by the Firebase ID token, not by
// origin, and the API uses no cookies, so a wildcard exposes nothing extra.
// Set [] to send no CORS headers, or a list of origins to restrict.
const corsOrigins = config.getObject("corsOrigins") ?? ["*"];
if (!Array.isArray(corsOrigins)) {
    throw new pulumi.RunError("corsOrigins must be a list of origins.");
}
const fredApiKey = config.requireSecret("fredApiKey");
const jevApiKey = config.requireSecret("jevApiKey");
const logLevel = config.get("logLevel") || "INFO";
// Cloud Run's IAM check accepts only Google identity tokens for granted accounts
// and would reject every Firebase token before the API sees it, so with authStack
// the service allows unauthenticated invocation and the API enforces sign-in.
// Without authStack, true would make the API fully open, so it remains opt-in.
const allowUnauthenticated = config.getBoolean("allowUnauthenticated") ?? Boolean(authStackName);
if (authStackName && !allowUnauthenticated) {
    pulumi.log.warn(
        "authStack is set but allowUnauthenticated is false: Cloud Run IAM will reject browsers' Firebase tokens.",
    );
}
const minInstances = config.getNumber("minInstances") ?? 0;
const maxInstances = config.getNumber("maxInstances") ?? 3;
const cpu = config.get("cpu") || "1";
const memory = config.get("memory") || "1Gi";
// Each analysis can run up to 300 s and the API responds within 310 s.
const requestTimeout = config.get("requestTimeout") || "330s";
const concurrency = config.getNumber("concurrency");
if (concurrency !== undefined && (!Number.isInteger(concurrency) || concurrency < 1 || concurrency > 80)) throw new pulumi.RunError("concurrency must be an integer from 1 to 80.");
const discussionSettings = readDiscussionSettings(config, { authStackName, serviceName });
const promotedImage = imageDigest(config.get("imageDigest"));
const releaseTag = config.get("releaseTag");
const sourceRevision = config.get("sourceRevision");
if (releaseTag && !/^[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}$/.test(releaseTag)) throw new pulumi.RunError("releaseTag is not a valid image tag.");
if (sourceRevision && !/^[a-f0-9]{40}$/.test(sourceRevision)) throw new pulumi.RunError("sourceRevision must be a full Git commit hash; record dirty-tree provenance separately.");

const repoRoot = path.resolve(__dirname, "..", "..", "..");

// ---- Required Google APIs -------------------------------------------------
const apis = ["run.googleapis.com", "artifactregistry.googleapis.com", "secretmanager.googleapis.com"].map(
    (service) =>
        new gcp.projects.Service(service.split(".")[0], {
            project,
            service,
            disableOnDestroy: false,
        }),
);

// ---- Container image ------------------------------------------------------
const repository = new gcp.artifactregistry.Repository(
    "images",
    {
        project,
        location: region,
        repositoryId,
        format: "DOCKER",
        description: "The Antagonist container images",
    },
    { dependsOn: apis },
);

const registryServer = `${region}-docker.pkg.dev`;
const imageName = pulumi.interpolate`${registryServer}/${project}/${repository.repositoryId}/api`;

// Built with BuildKit (buildx); requires a running Docker daemon.
const image = promotedImage ? null : new dockerBuild.Image("api-image", {
    context: { location: repoRoot },
    dockerfile: { location: path.join(repoRoot, "services", "api", "Dockerfile") },
    target: "runtime",
    platforms: [dockerBuild.Platform.Linux_amd64],
    push: true,
    tags: [pulumi.interpolate`${imageName}:latest`, ...(releaseTag ? [pulumi.interpolate`${imageName}:${releaseTag}`] : [])],
    labels: sourceRevision ? { "org.opencontainers.image.revision": sourceRevision } : {},
    registries: [
        {
            address: registryServer,
            username: "oauth2accesstoken",
            password: pulumi.secret(gcp.organizations.getClientConfigOutput().accessToken),
        },
    ],
}, { retainOnDelete: true });
// Deploy by digest so every new image rolls out a new Cloud Run revision.
const imageRef = promotedImage || pulumi.interpolate`${imageName}@${image.digest}`;

// ---- Secrets --------------------------------------------------------------
const runtimeAccount = new gcp.serviceaccount.Account("api-runtime", {
    project,
    accountId: `${serviceName}-run`.slice(0, 30),
    displayName: "The Antagonist API (Cloud Run runtime)",
});

function providerSecret(name, envName, value) {
    const secret = new gcp.secretmanager.Secret(
        name,
        {
            project,
            secretId: `${serviceName}-${name}`,
            replication: { auto: {} },
        },
        { dependsOn: apis },
    );
    const version = new gcp.secretmanager.SecretVersion(`${name}-version`, {
        secret: secret.id,
        secretData: value,
    });
    const access = new gcp.secretmanager.SecretIamMember(`${name}-access`, {
        project,
        secretId: secret.secretId,
        role: "roles/secretmanager.secretAccessor",
        member: pulumi.interpolate`serviceAccount:${runtimeAccount.email}`,
    });
    return {
        access,
        secretId: secret.secretId,
        env: {
            name: envName,
            valueSource: {
                // Pin the version so a new key value rolls out a new revision.
                secretKeyRef: { secret: secret.secretId, version: version.version },
            },
        },
    };
}

const fredSecret = providerSecret("fred-api-key", "FRED_API_KEY", fredApiKey);
const jevSecret = providerSecret("jev-api-key", "JEV_API_KEY", jevApiKey);

// ---- ERE access -----------------------------------------------------------
// The ERE service has no invokers of its own. This stack grants only the API
// runtime account roles/run.invoker on it, and the API attaches a Google ID
// token (audience = ERE URL) from the metadata server on each call.
let ereEnvs = [];
let ereInvoker = [];
const discussionDownstream = [];
if (ereStackName) {
    const ere = new pulumi.StackReference(ereStackName);
    const ereUrl = ere.requireOutput("url");
    const invoker = new gcp.cloudrunv2.ServiceIamMember("ere-api-invoker", {
        project: ere.requireOutput("project"),
        location: ere.requireOutput("region"),
        name: ere.requireOutput("serviceName"),
        role: "roles/run.invoker",
        member: pulumi.interpolate`serviceAccount:${runtimeAccount.email}`,
    });
    ereEnvs = [
        { name: "ERE_API_URL", value: ereUrl },
        { name: "ERE_AUTH", value: "google-id-token" },
    ];
    if (ereTimeoutSeconds !== undefined) {
        ereEnvs.push({ name: "ERE_TIMEOUT_SECONDS", value: String(ereTimeoutSeconds) });
    }
    if (ereOnDemand) {
        ereEnvs.push({
            name: "ERE_ON_DEMAND",
            value: ere.requireOutput("onDemandEnabled").apply((enabled) => {
                if (enabled !== true) {
                    throw new pulumi.RunError("Enable onDemand on the ERE stack before enabling ereOnDemand.");
                }
                return "true";
            }),
        });
    }
    if (ereModelContext) {
        ereEnvs.push({name: "ERE_MODEL_CONTEXT", value: ere.requireOutput("modelContextEnabled").apply((enabled) => {
            if (enabled !== true) throw new pulumi.RunError("Enable modelContext on the ERE stack before enabling ereModelContext.");
            return "true";
        })});
    }
    ereInvoker = [invoker];
    discussionDownstream.push({ name: "ere", project: ere.requireOutput("project"), region: ere.requireOutput("region"), serviceName: ere.requireOutput("serviceName"), envs: ereEnvs });
}

// ---- RAG access -----------------------------------------------------------
// The RAG service has no invokers of its own (the web app never calls it; only
// the API does). This grant makes the API runtime account its only invoker, and
// RAG_AUTH makes the API's RAG client attach a metadata-server ID token
// (audience = RAG URL), as ERE_AUTH does for ERE.
/** @type {import("@pulumi/pulumi").Input<string>} */
let ragUrl = ragApiUrl;
let ragAuthEnvs = [];
let ragInvoker = [];
if (ragStackName) {
    const rag = new pulumi.StackReference(ragStackName);
    ragUrl = rag.requireOutput("url");
    ragAuthEnvs = [{ name: "RAG_AUTH", value: "google-id-token" }];
    ragInvoker = [
        new gcp.cloudrunv2.ServiceIamMember("rag-api-invoker", {
            project: rag.requireOutput("project"),
            location: rag.requireOutput("region"),
            name: rag.requireOutput("serviceName"),
            role: "roles/run.invoker",
            member: pulumi.interpolate`serviceAccount:${runtimeAccount.email}`,
        }),
    ];
    discussionDownstream.push({ name: "rag", project: rag.requireOutput("project"), region: rag.requireOutput("region"), serviceName: rag.requireOutput("serviceName"), envs: [{ name: "RAG_API_URL", value: ragUrl }, ...ragAuthEnvs] });
}
if (!ragStackName) discussionDownstream.push({ name: "rag", envs: [{ name: "RAG_API_URL", value: ragUrl }] });

// ---- Chroma access ---------------------------------------------------------
// Chroma has no authentication; the data stack's VPC firewall admits only
// workloads carrying its client network tag. The API joins that VPC through
// Direct VPC egress with the tag. PRIVATE_RANGES_ONLY keeps Jev, FRED, ERE and
// other public endpoints on the normal internet path. The data stack's subnet
// must be in the same region as this service (`gcp:region`).
// The API code does not read CHROMA_URL today (RAG does, via services/rag_api);
// the env and network path are in place for direct use or a co-located RAG.
let chromaEnvs = [];
let vpcAccess;
if (dataStackName) {
    const data = new pulumi.StackReference(dataStackName);
    vpcAccess = {
        networkInterfaces: [
            {
                network: data.requireOutput("network"),
                subnetwork: data.requireOutput("subnetwork"),
                tags: [data.requireOutput("chromaClientTag")],
            },
        ],
        egress: "PRIVATE_RANGES_ONLY",
    };
    chromaEnvs = [{ name: "CHROMA_URL", value: data.requireOutput("chromaUrl") }];
}

// ---- Sign-in (Firebase) ----------------------------------------------------
// The auth stack owns the Firebase project and access policy. A policy change
// rolls out a new API revision; old auth stacks retain allowlist behavior.
let authEnvs = [];
if (authStackName) {
    const auth = new pulumi.StackReference(authStackName);
    authEnvs = [
        { name: "AUTH_MODE", value: "firebase" },
        { name: "AUTH_ACCESS_POLICY", value: auth.getOutput("accessPolicy").apply((policy) => policy || "allowlist") },
        { name: "FIREBASE_PROJECT_ID", value: auth.requireOutput("audience") },
        { name: "AUTH_ALLOWED_EMAILS", value: auth.requireOutput("allowedEmails").apply((list) => list.join(",")) },
    ];
}
const corsEnvs = corsOrigins.length ? [{ name: "CORS_ALLOWED_ORIGINS", value: corsOrigins.join(",") }] : [];
const discussion = createDiscussion({
    project, region, settings: discussionSettings, image: imageRef, apiAccount: runtimeAccount, apis,
    providerSecrets: { fred: fredSecret, jev: jevSecret }, downstream: discussionDownstream,
    generationKey: (discussionSettings.synthesis || discussionSettings.preparation || discussionSettings.claimPreparation) && discussionSettings.provider === "openai_compatible" ? config.requireSecret("discussionGenerationApiKey") : undefined,
    logLevel,
});

// ---- Cloud Run service ----------------------------------------------------
const healthProbe = { httpGet: { path: "/api/v1/health", port: 8000 } };

const service = new gcp.cloudrunv2.Service(
    "api",
    {
        project,
        name: serviceName,
        location: region,
        ingress: "INGRESS_TRAFFIC_ALL",
        deletionProtection: false,
        template: {
            serviceAccount: runtimeAccount.email,
            timeout: requestTimeout,
            ...(concurrency === undefined ? {} : { maxInstanceRequestConcurrency: concurrency }),
            scaling: { minInstanceCount: minInstances, maxInstanceCount: maxInstances },
            vpcAccess,
            containers: [
                {
                    image: imageRef,
                    ports: { containerPort: 8000 },
                    resources: { limits: { cpu, memory } },
                    envs: [
                        { name: "RAG_API_URL", value: ragUrl },
                        ...ragAuthEnvs,
                        { name: "LOG_LEVEL", value: logLevel },
                        fredSecret.env,
                        jevSecret.env,
                        ...ereEnvs,
                        ...chromaEnvs,
                        ...authEnvs,
                        ...corsEnvs,
                        ...discussion.apiEnvs,
                    ],
                    startupProbe: {
                        ...healthProbe,
                        initialDelaySeconds: 0,
                        periodSeconds: 5,
                        timeoutSeconds: 3,
                        failureThreshold: 12,
                    },
                    livenessProbe: {
                        ...healthProbe,
                        periodSeconds: 30,
                        timeoutSeconds: 5,
                        failureThreshold: 3,
                    },
                },
            ],
        },
    },
    { dependsOn: [...apis, fredSecret.access, jevSecret.access, ...ereInvoker, ...ragInvoker, ...discussion.dependencies] },
);

if (allowUnauthenticated) {
    new gcp.cloudrunv2.ServiceIamMember("api-public-invoker", {
        project,
        location: region,
        name: service.name,
        role: "roles/run.invoker",
        member: "allUsers",
    });
}

exports.url = service.uri;
exports.image = imageRef;
exports.serviceAccount = runtimeAccount.email;
exports.ragApiUrl = ragUrl;
exports.ereApiUrl = ereEnvs.length ? ereEnvs[0].value : "";
exports.chromaUrl = chromaEnvs.length ? chromaEnvs[0].value : "";
exports.authMode = authStackName ? "firebase" : "";
exports.corsOrigins = corsOrigins;
exports.sourceRevision = sourceRevision || "unrecorded";
exports.discussionEnabled = discussionSettings.enabled;
if (discussion.worker) {
    exports.discussionWorkerUrl = discussion.worker.uri;
    exports.discussionQueue = discussion.queue.name;
    exports.discussionDatabase = discussion.database.name;
    exports.discussionReconciler = discussion.scheduler.name;
    exports.discussionDashboard = discussion.dashboard.id;
}

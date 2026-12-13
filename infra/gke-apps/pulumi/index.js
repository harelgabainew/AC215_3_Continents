"use strict";

// Workloads of the GKE side-by-side copy, on the cluster from infra/gke/pulumi.
// Phase 2: the analysis API and the Discussion worker, with their own Discussion
// resources and a public Gateway. They call Cloud Run RAG and ERE with ID tokens
// until phases 3 and 4 add in-cluster copies.
// Phase 3: Chroma, an ingest job template and RAG (components chroma, ingest,
// rag); `rag: cluster` then points the GKE API and worker at in-cluster RAG.
// Phase 4: ERE (component ere) with the live bundle folder mounted read-only;
// `ere: cluster` then points them at in-cluster ERE.
//
// Isolation from production:
//   - Reads, never writes: the live Cloud Run API, worker, RAG, ERE and ingest job
//     (image, command, env) through data sources, the provider key versions they
//     reference, and the GKE and data stacks' outputs.
//   - New resources only: accounts, Discussion database, queue and reconciler,
//     address, DNS name, certificate and Kubernetes objects.
//   - Added IAM members only. The only grants on existing resources are
//     roles/run.invoker on Cloud Run RAG and ERE for the two new accounts,
//     while `rag` and `ere` are `cloudrun`, and read access to the reranker
//     release bucket for the GKE RAG account and to the ERE bundle bucket for
//     the GKE ERE account.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const k8s = require("@pulumi/kubernetes");
const { liveContainer, liveJobContainer, containerEnv, escapeValue } = require("./live");
const { workloadIdentity } = require("./identity");
const { createDiscussion } = require("./discussion");
const { createGateway, endpointsName } = require("./gateway");
const { createWorkload } = require("./workload");
const { createChroma, createIngest, createRag } = require("./rag");
const { createEre } = require("./ere");
const { createMonitoring } = require("./monitoring");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");
const region = gcpConfig.get("region") || "us-central1";
const config = new pulumi.Config();

const KNOWN_COMPONENTS = ["api", "worker", "chroma", "ingest", "rag", "ere"];
const components = config.getObject("components") || ["api", "worker"];
for (const component of components) {
    if (!KNOWN_COMPONENTS.includes(component)) {
        throw new pulumi.RunError(`Unknown component "${component}"; this stack supports ${KNOWN_COMPONENTS.join(", ")} so far.`);
    }
}
if (!components.includes("api") || !components.includes("worker")) {
    throw new pulumi.RunError("The API and the worker go together: the API dispatches Discussion stages to the worker.");
}
const has = (component) => components.includes(component);
for (const component of ["ingest", "rag"]) {
    if (has(component) && !has("chroma")) throw new pulumi.RunError(`Component "${component}" needs "chroma".`);
}
// `cloudrun`: the GKE callers use the Cloud Run service with ID tokens.
// `cluster`: they use the in-cluster copy, which must be a component.
const backendMode = (key, clusterComponent) => {
    const mode = config.get(key) || "cloudrun";
    if (mode === "cloudrun") return mode;
    if (mode === "cluster" && clusterComponent && has(clusterComponent)) return mode;
    if (mode === "cluster" && clusterComponent) throw new pulumi.RunError(`${key}: "cluster" needs the "${clusterComponent}" component.`);
    throw new pulumi.RunError(`${key}: only "cloudrun" is available until its in-cluster copy exists.`);
};

const settings = {
    gkeStack: config.require("gkeStack"),
    live: {
        api: config.get("liveApiService") || "antagonist-api",
        worker: config.get("liveWorkerService") || "antagonist-api-discussion",
        rag: config.get("liveRagService") || "antagonist-rag",
        ere: config.get("liveEreService") || "antagonist-ere",
        ingest: config.get("liveIngestJob") || "antagonist-ingest",
    },
    dataStack: config.get("dataStack") || "pamelafahimhlaing-gmail-com-org/antagonist-data/dev",
    rag: backendMode("rag", "rag"),
    ere: backendMode("ere", "ere"),
    chroma: { cpu: "250m", memory: "1Gi", diskSize: config.get("chromaDiskSize") || "10Gi" },
    ingest: { cpu: "2", memory: "8Gi", ephemeralStorage: "2Gi", deadlineSeconds: 3600 },
    // As on Cloud Run until measured.
    ragResources: { cpu: config.get("ragCpu") || "2", memory: config.get("ragMemory") || "8Gi", ephemeralStorage: "4Gi" },
    ereResources: { cpu: config.get("ereCpu") || "1", memory: config.get("ereMemory") || "1Gi" },
    hostname: config.get("hostname"),
    endpointsName: config.get("endpointsName") || "antagonist-gke",
    addressName: config.get("addressName") || "antagonist-gke-gateway",
    // Unset: production's limit, copied with the rest of the live env.
    maxDailyJobs: config.getNumber("maxDailyJobs"),
    discussion: {
        database: config.get("discussionDatabase") || "antagonist-gke-discussion",
        queue: config.get("discussionQueue") || "antagonist-gke-discussion",
        reconcilerJob: config.get("reconcilerJob") || "antagonist-gke-reconcile",
        reconcilerPaused: config.getBoolean("reconcilerPaused") ?? false,
        taskAccountId: "antagonist-gke-tasks",
        // Production's worker takes one stage per instance (Cloud Run concurrency
        // 1). A Kubernetes Service cannot promise that, so the GKE queue sends one
        // stage at a time instead of two.
        maxDispatches: config.getNumber("maxDispatches") ?? 1,
        reconcilerAccountId: "antagonist-gke-reconciler",
    },
};
const hostname = settings.hostname || endpointsName(project, settings.endpointsName);
const workerUrl = `https://${hostname}`;

// ---- Cluster -------------------------------------------------------------------
const gke = new pulumi.StackReference(settings.gkeStack);
const namespace = gke.requireOutput("namespace");
const token = gcp.organizations.getClientConfigOutput().accessToken;
const provider = new k8s.Provider("gke", {
    kubeconfig: pulumi.secret(pulumi.interpolate`apiVersion: v1
kind: Config
clusters:
- name: gke
  cluster:
    server: https://${gke.requireOutput("clusterEndpoint")}
    certificate-authority-data: ${gke.requireOutput("clusterCaCertificate")}
contexts:
- name: gke
  context:
    cluster: gke
    user: gke
current-context: gke
users:
- name: gke
  user:
    token: ${token}
`),
    deleteUnreachable: true,
});

// ---- Live production containers (read only) ------------------------------------
const liveApi = liveContainer({ project, region, name: settings.live.api });
const liveWorker = liveContainer({ project, region, name: settings.live.worker });
// An empty live command or args means "use the image's own"; leave it unset.
const orUnset = (list) => list.apply((items) => (items && items.length ? items.map(escapeValue) : undefined));
const liveValue = (container, name) =>
    container.apply((c) => ((c.envs || []).find((e) => e.name === name) || {}).value);

// ---- Accounts --------------------------------------------------------------------
const apiAccount = workloadIdentity({
    project, namespace, provider, name: "api", accountId: "antagonist-gke-api", displayName: "The Antagonist API (GKE copy)",
});
const workerAccount = workloadIdentity({
    project, namespace, provider, name: "worker", accountId: "antagonist-gke-worker", displayName: "Discussion stage worker (GKE copy)",
});

// ---- Discussion resources ----------------------------------------------------------
const discussion = createDiscussion({
    project,
    region,
    settings: settings.discussion,
    collection: liveValue(liveWorker, "DISCUSSION_FIRESTORE_COLLECTION"),
    maxAttempts: liveValue(liveWorker, "DISCUSSION_MAX_ATTEMPTS").apply((v) => Number(v || 2)),
    vertexProject: liveValue(liveWorker, "DISCUSSION_VERTEX_PROJECT").apply((v) => v || project),
    workerUrl,
    api: apiAccount,
    worker: workerAccount,
});
const alerts = createMonitoring({
    project, region, cluster: gke.requireOutput("clusterName"), namespace, queue: discussion.queue,
    settings: { enabled: config.getBoolean("alertsEnabled") ?? false,
        channels: config.getObject("notificationChannels") || [] },
});

// ---- Cloud Run RAG and ERE, while the GKE callers still use them -------------------
const invokers = [];
for (const [key, service] of [["rag", settings.live.rag], ["ere", settings.live.ere]]) {
    if (settings[key] !== "cloudrun") continue;
    for (const [name, account] of [["api", apiAccount], ["worker", workerAccount]]) {
        invokers.push(new gcp.cloudrunv2.ServiceIamMember(`${name}-invoke-cloudrun-${key}`, {
            project, location: region, name: service, role: "roles/run.invoker", member: account.member,
        }));
    }
}

// ---- Chroma, ingest, RAG (phase 3) and ERE (phase 4) in the cluster ------------------
let chroma;
let ingest;
let rag;
let ere;
if (has("chroma")) {
    const data = new pulumi.StackReference(settings.dataStack);
    chroma = createChroma({ namespace, provider, image: data.requireOutput("chromaImage"), settings: settings.chroma });
}
if (has("ingest")) {
    const liveIngest = liveJobContainer({ project, region, name: settings.live.ingest });
    ingest = createIngest({ project, namespace, provider, container: liveIngest, chroma, settings: settings.ingest });
}
if (has("rag")) {
    const liveRag = liveContainer({ project, region, name: settings.live.rag });
    rag = createRag({ project, namespace, provider, container: liveRag, chroma, settings: settings.ragResources });
}
if (has("ere")) {
    ere = createEre({ project, region, namespace, provider, name: settings.live.ere, settings: settings.ereResources });
}
// In-cluster calls need no ID token: a blank RAG_AUTH or ERE_AUTH turns it off.
// Switch while no GKE Discussion is in progress: jobs pin these values.
const ragOverrides = settings.rag === "cluster" ? { RAG_API_URL: rag.url, RAG_AUTH: "" } : {};
const ereOverrides = settings.ere === "cluster" ? { ERE_API_URL: ere.url, ERE_AUTH: "" } : {};

// ---- Environment: the live list with the GKE path's own values ----------------------
const discussionOverrides = {
    JEV_MIN_PROBABILITY: String(config.getNumber("jevMinProbability") ?? 0.65),
    DISCUSSION_DAILY_BUDGET_MULTIPLIER: String(config.getNumber("dailyBudgetMultiplier") ?? 1),
    ...ragOverrides,
    ...ereOverrides,
    DISCUSSION_FIRESTORE_DATABASE: discussion.database.name,
    DISCUSSION_QUEUE_NAME: discussion.queue.name,
    DISCUSSION_TASK_SERVICE_ACCOUNT: discussion.tasks.account.email,
    DISCUSSION_RECONCILER_SERVICE_ACCOUNT: discussion.reconciler.account.email,
    DISCUSSION_WORKER_URL: workerUrl,
    ...(settings.maxDailyJobs === undefined ? {} : { DISCUSSION_MAX_DAILY_JOBS: String(settings.maxDailyJobs) }),
    // The load balancer keeps idle backend connections for about 600 s; uvicorn
    // closes them after 5 s by default, which shows up as sporadic 502s. Cloud
    // Run does not need this.
    UVICORN_TIMEOUT_KEEP_ALIVE: "620",
};
const apiEnv = containerEnv({
    project, container: liveApi, secretName: "api-env",
    overrides: { ...discussionOverrides, K_SERVICE: "antagonist-gke-api",
        API_RATE_LIMIT_ENABLED: "true",
        API_ACCOUNT_REQUESTS_PER_WINDOW: String(config.getNumber("accountRequestsPerMinute") ?? 20),
        API_IP_REQUESTS_PER_WINDOW: String(config.getNumber("ipRequestsPerMinute") ?? 60),
        API_RATE_WINDOW_SECONDS: "60",
        // Global external Gateway appends client IP and LB IP; trust only GFE peers.
        API_PROXY_HOPS: "2", API_TRUSTED_PROXY_CIDRS: "130.211.0.0/22,35.191.0.0/16",
        UVICORN_PROXY_HEADERS: "false" },
});
const workerEnv = containerEnv({
    project, container: liveWorker, secretName: "worker-env",
    overrides: { ...discussionOverrides, K_SERVICE: "antagonist-gke-worker" },
});

// ---- Workloads ---------------------------------------------------------------------
// Grants, invoker members and Firestore fields first, so a pod never starts
// without the access it needs.
const ready = [
    ...discussion.grants, ...invokers, discussion.ttl, discussion.payloadIndex,
    ...(settings.rag === "cluster" ? [rag.deployment] : []),
    ...(settings.ere === "cluster" ? [ere.deployment] : []),
];
const api = createWorkload({
    namespace, provider, name: "api",
    image: liveApi.image, command: orUnset(liveApi.commands), args: orUnset(liveApi.args),
    env: apiEnv.env, stringData: apiEnv.stringData, secretVersions: apiEnv.secretVersions,
    account: apiAccount,
    dependsOn: ready,
    settings: {
        port: 8000, healthPath: "/api/v1/health", cpu: "1", memory: "1Gi",
        minReplicas: 1, maxReplicas: 3, scaleDownSeconds: 600,
        // The 120 s preStop hook leaves the original 330 s for API shutdown.
        drainSeconds: 60, gracePeriodSeconds: 450, timeoutSeconds: 330,
    },
});
const worker = createWorkload({
    namespace, provider, name: "worker",
    image: liveWorker.image, command: orUnset(liveWorker.commands), args: orUnset(liveWorker.args),
    env: workerEnv.env, stringData: workerEnv.stringData, secretVersions: workerEnv.secretVersions,
    account: workerAccount,
    dependsOn: ready,
    settings: {
        port: 8000, healthPath: "/health", cpu: "1", memory: "1Gi",
        minReplicas: 1, maxReplicas: 2, scaleDownSeconds: 1200,
        // The 180 s hook leaves 420 s of the 600 s grace period. Longer
        // stages still rely on Firestore leases and task retries if interrupted.
        drainSeconds: 120, gracePeriodSeconds: 600, timeoutSeconds: 960,
    },
});
const gateway = createGateway({ project, namespace, provider, settings, hostname, api, worker });

exports.hostname = hostname;
exports.gkeUrl = workerUrl;
exports.gatewayIp = gateway.address.address;
exports.certificate = gateway.certificate.name;
exports.apiImage = liveApi.image;
exports.apiServiceAccount = apiAccount.account.email;
exports.workerServiceAccount = workerAccount.account.email;
exports.discussionDatabase = discussion.database.name;
exports.discussionQueue = discussion.queue.name;
exports.discussionReconciler = discussion.scheduler.name;
exports.rag = settings.rag;
exports.ragImage = rag ? rag.deployment.spec.template.spec.containers[0].image : undefined;
exports.ingestImage = ingest ? ingest.image : undefined;
exports.chromaUrl = chroma ? chroma.url : undefined;
exports.ere = settings.ere;
exports.ereImage = ere ? ere.deployment.spec.template.spec.containers[0].image : undefined;
exports.ereBundle = ere ? ere.bundle.apply((b) => `gs://${b.bucket} ${b.mountOptions}`.trim()) : undefined;
exports.components = components;
exports.alertPolicies = alerts.map((alert) => alert.name);

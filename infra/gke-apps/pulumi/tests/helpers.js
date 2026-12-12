"use strict";

// Offline harness: every resource registration and invoke is answered by a mock,
// so no cloud credentials, cluster or network are needed.
const pulumi = require("@pulumi/pulumi");

const API_IMAGE = "us-central1-docker.pkg.dev/test-project/antagonist/api@sha256:" + "b".repeat(64);

const secretEnv = (name, secret, version) => ({
    name,
    value: "",
    valueSources: [{ secretKeyReves: [{ secret, version }] }],
});

const commonEnvs = [
    { name: "DISCUSSION_FIRESTORE_DATABASE", value: "antagonist-api-discussion-jobs" },
    { name: "DISCUSSION_FIRESTORE_COLLECTION", value: "discussion_jobs" },
    { name: "DISCUSSION_QUEUE_NAME", value: "antagonist-api-discussion" },
    { name: "DISCUSSION_TASK_SERVICE_ACCOUNT", value: "antagonist-api-dis-39be-tasks@test-project.iam.gserviceaccount.com" },
    { name: "DISCUSSION_RECONCILER_SERVICE_ACCOUNT", value: "antagonist-api-dis-39be-reconcile@test-project.iam.gserviceaccount.com" },
    { name: "DISCUSSION_WORKER_URL", value: "https://antagonist-api-discussion-123.us-central1.run.app" },
    { name: "DISCUSSION_MAX_DAILY_JOBS", value: "20" },
    { name: "DISCUSSION_MAX_ATTEMPTS", value: "2" },
    { name: "DISCUSSION_VERTEX_PROJECT", value: "test-project" },
    { name: "DISCUSSION_RELEASE_ID", value: API_IMAGE },
    { name: "RAG_API_URL", value: "https://antagonist-rag-x.a.run.app" },
    { name: "RAG_AUTH", value: "google-id-token" },
    { name: "ERE_AUTH", value: "google-id-token" },
    { name: "LOG_LEVEL", value: "INFO" },
    { name: "ODD_VALUE", value: "keep $(literal)" },
    secretEnv("FRED_API_KEY", "antagonist-api-fred-api-key", "1"),
    secretEnv("JEV_API_KEY", "projects/123/secrets/antagonist-api-jev-api-key", "2"),
];

const LIVE = {
    "antagonist-api": { image: API_IMAGE, commands: [], args: [], envs: [...commonEnvs, { name: "CORS_ALLOWED_ORIGINS", value: "*" }] },
    "antagonist-api-discussion": {
        image: API_IMAGE,
        commands: ["python"],
        args: ["-m", "uvicorn", "antagonist_api.discussion_worker:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"],
        envs: commonEnvs,
    },
};

const RAG_IMAGE = "us-central1-docker.pkg.dev/test-project/antagonist-data/rag@sha256:" + "c".repeat(64);
const INGEST_IMAGE = "us-central1-docker.pkg.dev/test-project/antagonist-data/rag@sha256:" + "d".repeat(64);
const CHROMA_IMAGE = "us-central1-docker.pkg.dev/test-project/dockerhub/chromadb/chroma:1.5.9";

LIVE["antagonist-rag"] = {
    image: RAG_IMAGE, commands: [], args: [],
    envs: [
        { name: "LOG_LEVEL", value: "INFO" },
        { name: "RERANKER_MODE", value: "active" },
        { name: "CHROMA_URL", value: "http://10.20.0.10:8000" },
        { name: "RERANKER_RELEASE_URI", value: "gs://test-project-reranker-releases" },
    ],
};
const ERE_IMAGE = "us-central1-docker.pkg.dev/test-project/antagonist-ere/ere@sha256:" + "e".repeat(64);
const ERE_BUNDLE_VOLUME = {
    name: "ere-bundle",
    gcs: [{ bucket: "test-project-ere-bundles", readOnly: true, mountOptions: ["only-dir=ere/runs/123/selection"] }],
};
LIVE["antagonist-ere"] = {
    image: ERE_IMAGE, commands: [], args: [],
    envs: [
        { name: "ERE_ACQUISITION_TIMEOUT_SECONDS", value: "25" },
        { name: "LOG_LEVEL", value: "INFO" },
        { name: "ERE_ARTIFACT_DIR", value: "/app/ere-bundle" },
        secretEnv("FRED_API_KEY", "antagonist-api-fred-api-key", "latest"),
    ],
    volumeMounts: [{ name: "ere-bundle", mountPath: "/app/ere-bundle" }],
};
const VOLUMES = { "antagonist-ere": [ERE_BUNDLE_VOLUME] };
const LIVE_JOBS = {
    "antagonist-ingest": {
        image: INGEST_IMAGE, commands: ["python"], args: ["-m", "services.rag_api.ingest"],
        envs: [{ name: "LOG_LEVEL", value: "INFO" }, { name: "CHROMA_URL", value: "http://10.20.0.10:8000" }],
    },
};

const DATA_OUTPUTS = { chromaImage: CHROMA_IMAGE };

const GKE_OUTPUTS = {
    clusterName: "antagonist-gke",
    namespace: "antagonist",
    clusterEndpoint: "203.0.113.10",
    clusterCaCertificate: "Y2EtZGF0YQ==",
};

const BASE_CONFIG = {
    "gcp:project": "test-project",
    "antagonist-gke-apps:gkeStack": "org/antagonist-gke/dev",
};

function setup(config = BASE_CONFIG) {
    const registrations = [];
    const calls = [];
    pulumi.runtime.setMocks(
        {
            newResource(args) {
                registrations.push(args);
                if (args.type === "pulumi:pulumi:StackReference") {
                    const outputs = /antagonist-data/.test(args.name) ? DATA_OUTPUTS : GKE_OUTPUTS;
                    return { id: args.name, state: { outputs } };
                }
                return {
                    id: `${args.name}-id`,
                    state: {
                        ...args.inputs,
                        email: `${args.inputs.accountId || args.name}@test-project.iam.gserviceaccount.com`,
                        name: args.inputs.name || args.name,
                        address: "198.51.100.7",
                    },
                };
            },
            call(args) {
                calls.push(args);
                switch (args.token) {
                    case "gcp:organizations/getClientConfig:getClientConfig":
                        return { accessToken: "fake-token", project: "test-project", region: "us-central1" };
                    case "gcp:organizations/getProject:getProject":
                        return { number: "123", projectId: "test-project" };
                    case "gcp:cloudrunv2/getService:getService": {
                        const live = LIVE[args.inputs.name];
                        if (!live) throw new Error(`no live service ${args.inputs.name}`);
                        return { name: args.inputs.name, templates: [{ containers: [live], volumes: VOLUMES[args.inputs.name] || [] }] };
                    }
                    case "gcp:cloudrunv2/getJob:getJob": {
                        const live = LIVE_JOBS[args.inputs.name];
                        if (!live) throw new Error(`no live job ${args.inputs.name}`);
                        return { name: args.inputs.name, templates: [{ templates: [{ containers: [live] }] }] };
                    }
                    case "gcp:secretmanager/getSecretVersion:getSecretVersion":
                        return { secretData: `value-of-${args.inputs.secret}-v${args.inputs.version}` };
                    default:
                        throw new Error(`unexpected invoke ${args.token}`);
                }
            },
        },
        "antagonist-gke-apps",
        "dev",
        false,
    );
    pulumi.runtime.setAllConfig(config);
    return {
        registrations,
        calls,
        byType: (type) => registrations.filter((r) => r.type === type),
        byName: (name, type) => registrations.find((r) => r.name === name && (!type || r.type === type)),
    };
}

// Resolves an input that may hold Outputs or mock-serialized secrets.
function plain(value) {
    if (value && typeof value === "object" && value["4dabf18193072939515e22adb298388d"]) return plain(value.value);
    if (Array.isArray(value)) return value.map(plain);
    if (value && typeof value === "object") {
        return Object.fromEntries(Object.entries(value).map(([k, v]) => [k, plain(v)]));
    }
    return value;
}

async function loadStack(extraConfig = {}) {
    const config = { ...BASE_CONFIG, ...extraConfig };
    for (const [key, value] of Object.entries(config)) if (typeof value !== "string") config[key] = JSON.stringify(value);
    const env = setup(config);
    for (const key of Object.keys(require.cache)) {
        if (/infra\/gke-apps\/pulumi\/(index|live|identity|discussion|gateway|workload|rag|ere)\.js$/.test(key.replace(/\\/g, "/"))) delete require.cache[key];
    }
    const stack = require("../index");
    const outputs = {};
    for (const [key, value] of Object.entries(stack)) {
        outputs[key] = await new Promise((resolve) => pulumi.output(value).apply(resolve));
    }
    // Let every registration settle.
    await new Promise((resolve) => setTimeout(resolve, 50));
    const input = (name, type) => plain((env.byName(name, type) || {}).inputs);
    return { ...env, stack, outputs, input };
}

module.exports = { loadStack, API_IMAGE, RAG_IMAGE, INGEST_IMAGE, CHROMA_IMAGE, ERE_IMAGE };

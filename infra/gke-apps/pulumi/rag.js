"use strict";

// Phase 3: Chroma, the ingest job template and the RAG API, in the cluster.
// GKE Chroma has its own index; it cannot reach, or be reached from, the
// production Chroma VM on the data network. RAG and ingest copy their image,
// command and environment from the live Cloud Run service and job.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const k8s = require("@pulumi/kubernetes");
const { containerEnv, escapeValue } = require("./live");
const { workloadIdentity } = require("./identity");
const { createWorkload } = require("./workload");

const CHROMA_PORT = 8000;
const CHROMA_URL = `http://chroma:${CHROMA_PORT}`;
const RAG_PORT = 8001;

// No Docker-style service-link variables (e.g. CHROMA_PORT=tcp://...): Chroma
// reads every CHROMA_* variable as its own config and crashes on them, and the
// apps configure their peers explicitly.
function createChroma({ namespace, provider, image, settings }) {
    const labels = { app: "chroma", "app.kubernetes.io/part-of": "the-antagonist" };
    const opts = { provider };
    // The image has bash but no curl, so probes use HTTP from the kubelet.
    const heartbeat = (extra) => ({ httpGet: { path: "/api/v2/heartbeat", port: CHROMA_PORT }, timeoutSeconds: 5, ...extra });

    const headless = new k8s.core.v1.Service(
        "chroma-headless",
        {
            metadata: { name: "chroma-headless", namespace, labels },
            spec: { clusterIP: "None", selector: { app: "chroma" }, ports: [{ name: "http", port: CHROMA_PORT }] },
        },
        opts,
    );
    const statefulSet = new k8s.apps.v1.StatefulSet(
        "chroma",
        {
            metadata: { name: "chroma", namespace, labels },
            spec: {
                serviceName: "chroma-headless",
                replicas: 1,
                selector: { matchLabels: { app: "chroma" } },
                template: {
                    metadata: { labels },
                    spec: {
                        enableServiceLinks: false,
                        // Chroma calls no Google API.
                        automountServiceAccountToken: false,
                        containers: [
                            {
                                name: "chroma",
                                image,
                                ports: [{ name: "http", containerPort: CHROMA_PORT }],
                                env: [{ name: "ANONYMIZED_TELEMETRY", value: "FALSE" }],
                                volumeMounts: [{ name: "data", mountPath: "/data" }],
                                resources: { requests: { cpu: settings.cpu, memory: settings.memory } },
                                startupProbe: heartbeat({ periodSeconds: 5, failureThreshold: 24 }),
                                readinessProbe: heartbeat({ periodSeconds: 10, failureThreshold: 3 }),
                                livenessProbe: heartbeat({ periodSeconds: 30, failureThreshold: 3 }),
                            },
                        ],
                    },
                },
                // The claim outlives the StatefulSet, so the index survives a
                // redeploy; `pulumi destroy` does not delete it (see README).
                volumeClaimTemplates: [
                    {
                        metadata: { name: "data" },
                        spec: {
                            accessModes: ["ReadWriteOnce"],
                            storageClassName: "standard-rwo",
                            resources: { requests: { storage: settings.diskSize } },
                        },
                    },
                ],
            },
        },
        { ...opts, dependsOn: [headless] },
    );
    const service = new k8s.core.v1.Service(
        "chroma",
        {
            metadata: { name: "chroma", namespace, labels },
            spec: { type: "ClusterIP", selector: { app: "chroma" }, ports: [{ name: "http", port: CHROMA_PORT, targetPort: CHROMA_PORT }] },
        },
        opts,
    );
    return { statefulSet, service, headless, url: CHROMA_URL };
}

// A suspended CronJob used only as a template: each run is
// `kubectl create job --from=cronjob/ingest <name>`.
function createIngest({ project, namespace, provider, container, chroma, settings }) {
    const opts = { provider };
    const env = containerEnv({ project, container, secretName: "ingest-env", overrides: { CHROMA_URL: chroma.url } });
    const account = new k8s.core.v1.ServiceAccount(
        "ingest",
        { metadata: { name: "ingest", namespace }, automountServiceAccountToken: false },
        opts,
    );
    const secret = new k8s.core.v1.Secret(
        "ingest-env",
        { metadata: { name: "ingest-env", namespace }, type: "Opaque", stringData: env.stringData },
        opts,
    );
    const orUnset = (list) => list.apply((items) => (items && items.length ? items.map(escapeValue) : undefined));
    const cronJob = new k8s.batch.v1.CronJob(
        "ingest",
        {
            metadata: { name: "ingest", namespace },
            spec: {
                suspend: true,
                schedule: "0 0 1 1 *",
                concurrencyPolicy: "Forbid",
                jobTemplate: {
                    spec: {
                        backoffLimit: 1,
                        activeDeadlineSeconds: settings.deadlineSeconds,
                        ttlSecondsAfterFinished: 7 * 24 * 3600,
                        template: {
                            metadata: { labels: { app: "ingest", "app.kubernetes.io/part-of": "the-antagonist" } },
                            spec: {
                                enableServiceLinks: false,
                                serviceAccountName: "ingest",
                                restartPolicy: "Never",
                                containers: [
                                    {
                                        name: "ingest",
                                        image: container.image,
                                        command: orUnset(container.commands),
                                        args: orUnset(container.args),
                                        env: env.env,
                                        resources: {
                                            requests: { cpu: settings.cpu, memory: settings.memory, "ephemeral-storage": settings.ephemeralStorage },
                                        },
                                    },
                                ],
                            },
                        },
                    },
                },
            },
        },
        { ...opts, dependsOn: [account, secret, chroma.service] },
    );
    return { cronJob, account, image: container.image };
}

function releaseBucket(uri) {
    const match = /^gs:\/\/([^/]+)/.exec(uri || "");
    return match ? match[1] : undefined;
}

function createRag({ project, namespace, provider, container, chroma, settings, dependsOn = [] }) {
    const account = workloadIdentity({
        project, namespace, provider, name: "rag", accountId: "antagonist-gke-rag", displayName: "The Antagonist RAG API (GKE copy)",
    });
    // Read access to the reranker release bucket, as the Cloud Run RAG account
    // has: an added member on the pipeline's bucket.
    const releaseUri = container.apply((c) => ((c.envs || []).find((e) => e.name === "RERANKER_RELEASE_URI") || {}).value);
    const grants = [
        new gcp.storage.BucketIAMMember("rag-reranker-release-reader", {
            bucket: releaseUri.apply((uri) => {
                const bucket = releaseBucket(uri);
                if (!bucket) throw new pulumi.RunError("Cloud Run RAG has no gs:// RERANKER_RELEASE_URI to copy read access for.");
                return bucket;
            }),
            role: "roles/storage.objectViewer",
            member: account.member,
        }),
    ];
    const env = containerEnv({ project, container, secretName: "rag-env", overrides: { CHROMA_URL: chroma.url } });
    const workload = createWorkload({
        namespace, provider, name: "rag",
        image: container.image,
        command: container.commands.apply((c) => (c && c.length ? c.map(escapeValue) : undefined)),
        args: container.args.apply((a) => (a && a.length ? a.map(escapeValue) : undefined)),
        env: env.env,
        // RAG reports the revision that answered /ready; the pod name serves.
        extraEnv: [{ name: "K_REVISION", valueFrom: { fieldRef: { fieldPath: "metadata.name" } } }],
        stringData: env.stringData,
        secretVersions: env.secretVersions,
        account,
        dependsOn: [...grants, chroma.service, ...dependsOn],
        settings: {
            port: RAG_PORT,
            // TCP probes, as on Cloud Run: /ready returns 503 while the index is
            // incomplete, which must not restart the pod.
            healthPath: undefined,
            startup: { periodSeconds: 10, failureThreshold: 24 },
            cpu: settings.cpu,
            memory: settings.memory,
            ephemeralStorage: settings.ephemeralStorage,
            minReplicas: 1,
            maxReplicas: 1,
            gracePeriodSeconds: 60,
        },
    });
    return { ...workload, url: `http://rag:${RAG_PORT}`, releaseUri, grants };
}

module.exports = { createChroma, createIngest, createRag, releaseBucket, CHROMA_URL };

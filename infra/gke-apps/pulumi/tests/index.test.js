"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const { loadStack, API_IMAGE, RAG_IMAGE, INGEST_IMAGE, CHROMA_IMAGE, ERE_IMAGE } = require("./helpers");
const { planEnv, escapeValue } = require("../live");
const { bundleOf } = require("../ere");

const HOST = "antagonist-gke.endpoints.test-project.cloud.goog";
const DEPLOYMENT = "kubernetes:apps/v1:Deployment";
const envOf = (deployment) => Object.fromEntries(deployment.spec.template.spec.containers[0].env.map((e) => [e.name, e.value ?? e.valueFrom]));

test("GKE alerts follow the actual queue and container logs with selected channels", async () => {
    const channel = "projects/test-project/notificationChannels/test";
    const { input, byType, outputs } = await loadStack({
        "antagonist-gke-apps:alertsEnabled": true,
        "antagonist-gke-apps:notificationChannels": [channel],
    });
    assert.equal(byType("gcp:monitoring/alertPolicy:AlertPolicy").length, 2);
    const delay = input("gke-dispatch-delay");
    assert.equal(delay.enabled, true);
    assert.deepEqual(delay.notificationChannels, [channel]);
    assert.match(delay.conditions[0].conditionThreshold.filter, /queue_id="antagonist-gke-discussion"/);
    assert.equal(delay.conditions[0].conditionThreshold.thresholdValue, 300000);
    const error = input("gke-service-errors");
    const filter = error.conditions[0].conditionMatchedLog.filter;
    assert.match(filter, /resource.type="k8s_container"/);
    assert.match(filter, /cluster_name="antagonist-gke"/);
    assert.match(filter, /namespace_name="antagonist"/);
    assert.doesNotMatch(filter, /cloud_run_revision/);
    assert.equal(error.alertStrategy.notificationRateLimit.period, "300s");
    assert.equal(outputs.alertPolicies.length, 2);
    const env = envOf(input("api", DEPLOYMENT));
    assert.equal(env.API_RATE_LIMIT_ENABLED, "true");
    assert.equal(env.API_PROXY_HOPS, "2");
    assert.equal(env.UVICORN_PROXY_HEADERS, "false");
});

test("enabled alerts cannot silently have no recipient", () => {
    const { createMonitoring } = require("../monitoring");
    assert.throws(() => createMonitoring({project: "test-project", settings: {enabled: true, channels: []}}), /notificationChannels/);
    assert.throws(() => createMonitoring({project: "test-project", settings: {enabled: true, channels: ["projects/other/notificationChannels/x"]}}), /notificationChannels/);
});

test("planEnv replaces and appends overrides and separates secret references", () => {
    const plan = planEnv(
        [
            { name: "A", value: "1" },
            { name: "KEY", value: "", valueSources: [{ secretKeyReves: [{ secret: "projects/9/secrets/k", version: "3" }] }] },
        ],
        { A: "2", B: "3" },
    );
    assert.deepEqual(plan.plain, [{ name: "A", value: "2" }, { name: "B", value: "3" }]);
    assert.deepEqual(plan.secrets, [{ name: "KEY", secret: "k", version: "3" }]);
    assert.equal(escapeValue("a $(b)"), "a $$(b)");
    assert.equal(escapeValue("p$$w"), "p$$$$w");
});

test("the API runs the live image with production's env and the GKE path's own Discussion values", async () => {
    const { input } = await loadStack();
    const deployment = input("api", DEPLOYMENT);
    const container = deployment.spec.template.spec.containers[0];
    assert.equal(container.image, API_IMAGE);
    assert.equal(container.command, undefined, "the image's own CMD runs the API");
    const env = envOf(deployment);
    assert.equal(env.DISCUSSION_FIRESTORE_DATABASE, "antagonist-gke-discussion");
    assert.equal(env.DISCUSSION_QUEUE_NAME, "antagonist-gke-discussion");
    assert.equal(env.DISCUSSION_TASK_SERVICE_ACCOUNT, "antagonist-gke-tasks@test-project.iam.gserviceaccount.com");
    assert.equal(env.DISCUSSION_RECONCILER_SERVICE_ACCOUNT, "antagonist-gke-reconciler@test-project.iam.gserviceaccount.com");
    assert.equal(env.DISCUSSION_WORKER_URL, `https://${HOST}`);
    assert.equal(env.DISCUSSION_MAX_DAILY_JOBS, "20", "production's limit unless maxDailyJobs is set");
    assert.equal(env.K_SERVICE, "antagonist-gke-api");
    // Copied unchanged from production.
    assert.equal(env.DISCUSSION_FIRESTORE_COLLECTION, "discussion_jobs");
    assert.equal(env.DISCUSSION_RELEASE_ID, API_IMAGE);
    assert.equal(env.RAG_API_URL, "https://antagonist-rag-x.a.run.app");
    assert.equal(env.RAG_AUTH, "google-id-token");
    assert.equal(env.CORS_ALLOWED_ORIGINS, "*");
    assert.equal(env.ODD_VALUE, "keep $$(literal)");
    assert.equal(env.UVICORN_TIMEOUT_KEEP_ALIVE, "620");
    assert.deepEqual(env.FRED_API_KEY, { secretKeyRef: { name: "api-env", key: "FRED_API_KEY" } });
    assert.deepEqual(env.JEV_API_KEY, { secretKeyRef: { name: "api-env", key: "JEV_API_KEY" } });
});

test("no production Discussion name survives in either workload's env", async () => {
    const { input } = await loadStack();
    for (const name of ["api", "worker"]) {
        const text = JSON.stringify(envOf(input(name, DEPLOYMENT)));
        // Production's database, its task and reconciler accounts, and its worker URL.
        assert.doesNotMatch(text, /antagonist-api-discussion-jobs|39be|antagonist-api-discussion-123/);
        assert.notEqual(envOf(input(name, DEPLOYMENT)).DISCUSSION_QUEUE_NAME, "antagonist-api-discussion");
    }
});

test("the worker runs the live command with its own K_SERVICE", async () => {
    const { input } = await loadStack();
    const deployment = input("worker", DEPLOYMENT);
    const container = deployment.spec.template.spec.containers[0];
    assert.deepEqual(container.command, ["python"]);
    assert.deepEqual(container.args.slice(0, 3), ["-m", "uvicorn", "antagonist_api.discussion_worker:app"]);
    assert.equal(envOf(deployment).K_SERVICE, "antagonist-gke-worker");
    assert.equal(envOf(deployment).UVICORN_TIMEOUT_KEEP_ALIVE, "620");
    assert.equal(deployment.spec.template.spec.serviceAccountName, "worker");
    assert.equal(deployment.spec.template.spec.terminationGracePeriodSeconds, 600);
    assert.equal(deployment.spec.template.spec.enableServiceLinks, false);
    assert.deepEqual(container.resources.requests, { cpu: "1", memory: "1Gi" });
});

test("provider keys come from the referenced versions into a Kubernetes Secret", async () => {
    const { input, calls } = await loadStack();
    const secret = input("api-env", "kubernetes:core/v1:Secret");
    assert.deepEqual(secret.stringData, {
        FRED_API_KEY: "value-of-antagonist-api-fred-api-key-v1",
        JEV_API_KEY: "value-of-antagonist-api-jev-api-key-v2",
    });
    const reads = calls.filter((c) => c.token === "gcp:secretmanager/getSecretVersion:getSecretVersion").map((c) => `${c.inputs.secret}@${c.inputs.version}`);
    assert.ok(reads.includes("antagonist-api-fred-api-key@1"));
    assert.ok(reads.includes("antagonist-api-jev-api-key@2"));
    assert.equal(
        input("api", DEPLOYMENT).spec.template.metadata.annotations["antagonist/secret-versions"],
        "FRED_API_KEY=antagonist-api-fred-api-key/1,JEV_API_KEY=antagonist-api-jev-api-key/2",
    );
});

test("the GKE path has its own database, queue and reconciler", async () => {
    const { input } = await loadStack();
    const database = input("discussion-database");
    assert.equal(database.name, "antagonist-gke-discussion");
    assert.equal(database.deletionPolicy, "DELETE");
    assert.equal(input("discussion-expiry").collection, "discussion_jobs");
    const queue = input("discussion-queue");
    assert.equal(queue.name, "antagonist-gke-discussion");
    assert.equal(queue.rateLimits.maxConcurrentDispatches, 1, "one stage at a time, as production's one-per-instance worker");
    assert.equal(queue.retryConfig.maxAttempts, 2);
    const job = input("discussion-reconcile");
    assert.equal(job.name, "antagonist-gke-reconcile");
    assert.equal(job.httpTarget.uri, `https://${HOST}/internal/discussions/reconcile`);
    assert.deepEqual(job.httpTarget.oidcToken, {
        serviceAccountEmail: "antagonist-gke-reconciler@test-project.iam.gserviceaccount.com",
        audience: `https://${HOST}`,
    });
});

test("every grant is an added member, and only RAG and ERE invoker grants touch existing resources", async () => {
    const { registrations, input, byType } = await loadStack();
    assert.deepEqual(registrations.filter((r) => /Iam(Policy|Binding)|IAM(Policy|Binding)/.test(r.type)).map((r) => r.type), []);
    // No Cloud Run service, secret or production account is created or changed.
    assert.equal(byType("gcp:cloudrunv2/service:Service").length, 0);
    assert.equal(byType("gcp:secretmanager/secret:Secret").length, 0);
    assert.equal(byType("gcp:secretmanager/secretIamMember:SecretIamMember").length, 0);

    const invokers = byType("gcp:cloudrunv2/serviceIamMember:ServiceIamMember").map((r) => `${r.inputs.name} ${r.inputs.role}`).sort();
    assert.deepEqual(invokers, [
        "antagonist-ere roles/run.invoker",
        "antagonist-ere roles/run.invoker",
        "antagonist-rag roles/run.invoker",
        "antagonist-rag roles/run.invoker",
    ]);
    for (const name of ["api", "worker"]) {
        const store = input(`${name}-discussion-store`);
        assert.equal(store.role, "roles/datastore.user");
        assert.equal(store.condition.expression, 'resource.name == "projects/test-project/databases/antagonist-gke-discussion"');
    }
    const members = registrations
        .filter((r) => /IamMember|IAMMember/.test(r.type))
        .map((r) => plain(r.inputs.member));
    for (const member of members) {
        assert.match(member, /antagonist-gke-|svc\.id\.goog|gcp-sa-cloudtasks/, member);
    }
});

test("each pod's Kubernetes account maps to its new Google account", async () => {
    const { input } = await loadStack();
    assert.equal(input("api", "kubernetes:core/v1:ServiceAccount").metadata.annotations["iam.gke.io/gcp-service-account"], "antagonist-gke-api@test-project.iam.gserviceaccount.com");
    assert.equal(input("api-workload-identity").member, "serviceAccount:test-project.svc.id.goog[antagonist/api]");
    assert.equal(input("worker-workload-identity").member, "serviceAccount:test-project.svc.id.goog[antagonist/worker]");
});

test("the Gateway serves one cloud.goog hostname, routes /internal/ to the worker, and sets timeouts", async () => {
    const { input, outputs } = await loadStack();
    assert.equal(outputs.hostname, HOST);
    assert.equal(outputs.gkeUrl, `https://${HOST}`);
    const dns = input("gateway-dns");
    assert.equal(dns.serviceName, HOST);
    assert.match(dns.openapiConfig, /target: "198\.51\.100\.7"/);
    assert.deepEqual(input("gateway-cert").managed.domains, [HOST]);
    const gateway = input("gateway");
    assert.equal(gateway.spec.gatewayClassName, "gke-l7-global-external-managed");
    assert.deepEqual(gateway.spec.addresses, [{ type: "NamedAddress", value: "antagonist-gke-gateway" }]);
    assert.equal(gateway.spec.listeners[0].tls.options["networking.gke.io/pre-shared-certs"], "gateway-cert");
    const rules = input("route").spec.rules;
    assert.deepEqual(rules.map((r) => [r.matches[0].path.value, r.backendRefs[0].name]), [["/internal/", "worker"], ["/", "api"]]);
    assert.equal(input("api-backend-policy").spec.default.timeoutSec, 330);
    assert.equal(input("worker-backend-policy").spec.default.timeoutSec, 960);
    assert.equal(input("api-health-policy").spec.default.config.httpHealthCheck.requestPath, "/api/v1/health");
    assert.equal(input("worker-health-policy").spec.default.config.httpHealthCheck.requestPath, "/health");
});

test("a configured hostname skips the cloud.goog name", async () => {
    const { input, byName } = await loadStack({ "antagonist-gke-apps:hostname": "gke.example.org" });
    assert.equal(byName("gateway-dns"), undefined);
    assert.deepEqual(input("gateway-cert").managed.domains, ["gke.example.org"]);
    assert.equal(envOf(input("api", DEPLOYMENT)).DISCUSSION_WORKER_URL, "https://gke.example.org");
});

test("settings that need missing parts are refused", async () => {
    await assert.rejects(loadStack({ "antagonist-gke-apps:rag": "cluster" }), /needs the "rag" component/);
    await assert.rejects(loadStack({ "antagonist-gke-apps:ere": "cluster" }), /needs the "ere" component/);
    await assert.rejects(loadStack({ "antagonist-gke-apps:components": ["api"] }), /go together/);
    await assert.rejects(loadStack({ "antagonist-gke-apps:components": ["api", "worker", "rag"] }), /needs "chroma"/);
    await assert.rejects(loadStack({ "antagonist-gke-apps:components": ["api", "worker", "search"] }), /Unknown component/);
});

const PHASE3 = { "antagonist-gke-apps:components": ["api", "worker", "chroma", "ingest", "rag"] };

test("phase 2 alone creates no Chroma, ingest or RAG objects", async () => {
    const { byName, outputs } = await loadStack();
    assert.equal(byName("chroma"), undefined);
    assert.equal(byName("ingest"), undefined);
    assert.equal(byName("rag", DEPLOYMENT), undefined);
    assert.equal(outputs.chromaUrl, undefined);
});

test("Chroma runs the data stack's image with its own disk", async () => {
    const { input } = await loadStack(PHASE3);
    const set = input("chroma", "kubernetes:apps/v1:StatefulSet");
    const container = set.spec.template.spec.containers[0];
    assert.equal(container.image, CHROMA_IMAGE);
    assert.deepEqual(container.volumeMounts, [{ name: "data", mountPath: "/data" }]);
    assert.equal(container.readinessProbe.httpGet.path, "/api/v2/heartbeat");
    assert.equal(set.spec.volumeClaimTemplates[0].spec.storageClassName, "standard-rwo");
    assert.equal(set.spec.volumeClaimTemplates[0].spec.resources.requests.storage, "10Gi");
    assert.equal(set.spec.template.spec.automountServiceAccountToken, false);
    // A Service named chroma would otherwise inject CHROMA_PORT=tcp://..., which
    // Chroma reads as its own port setting and crashes on.
    assert.equal(set.spec.template.spec.enableServiceLinks, false);
    assert.equal(input("chroma", "kubernetes:core/v1:Service").spec.type, "ClusterIP");
});

test("ingest is a suspended template running the live job's image against in-cluster Chroma", async () => {
    const { input } = await loadStack(PHASE3);
    const cron = input("ingest", "kubernetes:batch/v1:CronJob");
    assert.equal(cron.spec.suspend, true);
    const job = cron.spec.jobTemplate.spec;
    assert.equal(job.backoffLimit, 1);
    assert.equal(job.template.spec.enableServiceLinks, false);
    assert.equal(job.activeDeadlineSeconds, 3600);
    const container = job.template.spec.containers[0];
    assert.equal(container.image, INGEST_IMAGE);
    assert.deepEqual(container.command, ["python"]);
    assert.deepEqual(container.args, ["-m", "services.rag_api.ingest"]);
    assert.equal(envOf({ spec: { template: { spec: { containers: [container] } } } }).CHROMA_URL, "http://chroma:8000");
    assert.deepEqual(container.resources.requests, { cpu: "2", memory: "8Gi", "ephemeral-storage": "2Gi" });
});

test("RAG runs the live image against in-cluster Chroma with TCP probes and one replica", async () => {
    const { input, byName, outputs } = await loadStack(PHASE3);
    const deployment = input("rag", DEPLOYMENT);
    const container = deployment.spec.template.spec.containers[0];
    assert.equal(container.image, RAG_IMAGE);
    assert.equal(outputs.ragImage, RAG_IMAGE);
    assert.equal(deployment.spec.replicas, 1);
    assert.equal(byName("rag", "kubernetes:autoscaling/v2:HorizontalPodAutoscaler"), undefined);
    const env = envOf(deployment);
    assert.equal(env.CHROMA_URL, "http://chroma:8000");
    assert.equal(env.RERANKER_RELEASE_URI, "gs://test-project-reranker-releases");
    assert.deepEqual(env.K_REVISION, { fieldRef: { fieldPath: "metadata.name" } });
    assert.deepEqual(container.startupProbe.tcpSocket, { port: 8001 });
    assert.equal(container.startupProbe.periodSeconds, 10);
    assert.equal(container.startupProbe.failureThreshold, 24);
    assert.equal(container.readinessProbe.httpGet, undefined);
    assert.deepEqual(container.resources.requests, { cpu: "2", memory: "8Gi", "ephemeral-storage": "4Gi" });
    assert.equal(deployment.spec.template.spec.serviceAccountName, "rag");
    assert.equal(deployment.spec.template.spec.enableServiceLinks, false);
    const reader = input("rag-reranker-release-reader");
    assert.equal(reader.bucket, "test-project-reranker-releases");
    assert.equal(reader.role, "roles/storage.objectViewer");
    assert.equal(reader.member, "serviceAccount:antagonist-gke-rag@test-project.iam.gserviceaccount.com");
});

test("with rag: cloudrun the callers keep Cloud Run RAG", async () => {
    const { input, byName } = await loadStack(PHASE3);
    const env = envOf(input("api", DEPLOYMENT));
    assert.equal(env.RAG_API_URL, "https://antagonist-rag-x.a.run.app");
    assert.equal(env.RAG_AUTH, "google-id-token");
    assert.ok(byName("api-invoke-cloudrun-rag"));
});

test("rag: cluster points both callers at in-cluster RAG and drops the Cloud Run RAG grants", async () => {
    const { input, byName } = await loadStack({ ...PHASE3, "antagonist-gke-apps:rag": "cluster" });
    for (const name of ["api", "worker"]) {
        const env = envOf(input(name, DEPLOYMENT));
        assert.equal(env.RAG_API_URL, "http://rag:8001");
        assert.equal(env.RAG_AUTH, "");
        assert.equal(env.ERE_AUTH, "google-id-token", "ERE stays on Cloud Run with ID tokens");
        assert.equal(byName(`${name}-invoke-cloudrun-rag`), undefined);
        assert.ok(byName(`${name}-invoke-cloudrun-ere`), "ERE stays on Cloud Run");
    }
});

const PHASE4 = { "antagonist-gke-apps:components": ["api", "worker", "chroma", "ingest", "rag", "ere"], "antagonist-gke-apps:rag": "cluster" };

test("Gateway rollouts overlap replicas and drain connections before stopping pods", async () => {
    const { input } = await loadStack({ ...PHASE4, "antagonist-gke-apps:ere": "cluster" });
    for (const [name, drain, grace, remaining] of [["api", 60, 450, 330], ["worker", 120, 600, 420]]) {
        const policy = input(`${name}-backend-policy`).spec;
        const spec = input(name, DEPLOYMENT).spec;
        const pod = spec.template.spec;
        assert.equal(policy.targetRef.name, name);
        assert.deepEqual(policy.default.connectionDraining, { drainingTimeoutSec: drain });
        assert.deepEqual(pod.containers[0].lifecycle, { preStop: { sleep: { seconds: drain + 60 } } });
        assert.equal(pod.terminationGracePeriodSeconds, grace);
        assert.equal(grace - pod.containers[0].lifecycle.preStop.sleep.seconds, remaining);
        assert.equal(spec.minReadySeconds, 60);
        assert.deepEqual(spec.strategy.rollingUpdate, { maxUnavailable: 0, maxSurge: 1 });
    }
});

test("internal RAG and ERE pods do not inherit the Gateway shutdown delay", async () => {
    const { input, byName } = await loadStack({ ...PHASE4, "antagonist-gke-apps:ere": "cluster" });
    for (const name of ["rag", "ere"]) {
        const spec = input(name, DEPLOYMENT).spec;
        const pod = spec.template.spec;
        assert.equal(spec.minReadySeconds, undefined);
        assert.equal(pod.containers[0].lifecycle, undefined);
        assert.equal(byName(`${name}-backend-policy`), undefined);
    }
});

test("phase 3 alone creates no ERE objects", async () => {
    const { byName, outputs } = await loadStack(PHASE3);
    assert.equal(byName("ere", DEPLOYMENT), undefined);
    assert.equal(byName("ere-bundle-reader"), undefined);
    assert.equal(outputs.ereImage, undefined);
});

test("ERE runs the live image with the live bundle folder mounted read-only through Cloud Storage FUSE", async () => {
    const { input, byName, outputs } = await loadStack(PHASE4);
    const deployment = input("ere", DEPLOYMENT);
    const pod = deployment.spec.template;
    const container = pod.spec.containers[0];
    assert.equal(container.image, ERE_IMAGE);
    assert.equal(outputs.ereImage, ERE_IMAGE);
    assert.equal(outputs.ereBundle, "gs://test-project-ere-bundles only-dir=ere/runs/123/selection");
    assert.equal(pod.metadata.annotations["gke-gcsfuse/volumes"], "true");
    assert.deepEqual(pod.spec.volumes, [{
        name: "ere-bundle",
        csi: {
            driver: "gcsfuse.csi.storage.gke.io",
            readOnly: true,
            volumeAttributes: { bucketName: "test-project-ere-bundles", mountOptions: "only-dir=ere/runs/123/selection" },
        },
    }]);
    assert.deepEqual(container.volumeMounts, [{ name: "ere-bundle", mountPath: "/app/ere-bundle", readOnly: true }]);
    const env = envOf(deployment);
    assert.equal(env.ERE_ARTIFACT_DIR, "/app/ere-bundle");
    assert.equal(env.ERE_ACQUISITION_TIMEOUT_SECONDS, "25");
    assert.equal(env.FRED_API_KEY.secretKeyRef.name, "ere-env");
    assert.equal(input("ere-env").stringData.FRED_API_KEY, "value-of-antagonist-api-fred-api-key-vlatest");
    assert.deepEqual(container.startupProbe.httpGet, { path: "/api/v3/ready", port: 8003 });
    assert.deepEqual(container.readinessProbe.httpGet, { path: "/api/v3/ready", port: 8003 });
    assert.deepEqual(container.livenessProbe.httpGet, { path: "/api/v1/health", port: 8003 });
    assert.deepEqual(container.resources.requests, { cpu: "1", memory: "1Gi" });
    assert.equal(pod.spec.serviceAccountName, "ere");
    assert.equal(pod.spec.enableServiceLinks, false);
    const autoscaler = input("ere", "kubernetes:autoscaling/v2:HorizontalPodAutoscaler");
    assert.equal(autoscaler.spec.minReplicas, 1);
    assert.equal(autoscaler.spec.maxReplicas, 2);
    const reader = input("ere-bundle-reader");
    assert.equal(reader.bucket, "test-project-ere-bundles");
    assert.equal(reader.role, "roles/storage.objectViewer");
    assert.equal(reader.member, "serviceAccount:antagonist-gke-ere@test-project.iam.gserviceaccount.com");
    assert.equal(input("ere-workload-identity").member, "serviceAccount:test-project.svc.id.goog[antagonist/ere]");
    assert.ok(byName("api-invoke-cloudrun-ere"), "callers stay on Cloud Run ERE until ere: cluster");
});

test("the other workloads keep one probe path and no volumes", async () => {
    const { input } = await loadStack(PHASE4);
    const container = input("api", DEPLOYMENT).spec.template.spec.containers[0];
    assert.equal(container.startupProbe.httpGet.path, "/api/v1/health");
    assert.equal(container.livenessProbe.httpGet.path, "/api/v1/health");
    assert.equal(container.volumeMounts, undefined);
    assert.equal(input("api", DEPLOYMENT).spec.template.spec.volumes, undefined);
});

test("a live ERE without exactly one GCS bundle mount is refused", () => {
    const volume = (name) => ({ name, gcs: [{ bucket: "b", mountOptions: [] }] });
    const template = (mounts, volumes) => ({ containers: [{ volumeMounts: mounts }], volumes });
    assert.throws(() => bundleOf(template([], [volume("ere-bundle")])), /0 GCS mounts/);
    assert.throws(() => bundleOf(template(
        [{ name: "a", mountPath: "/a" }, { name: "b", mountPath: "/b" }], [volume("a"), volume("b")],
    )), /2 GCS mounts/);
    assert.throws(() => bundleOf(template(
        [{ name: "a", mountPath: "/a" }], [{ name: "a", gcs: [{ bucket: "" }] }],
    )), /names no bucket/);
    assert.deepEqual(
        bundleOf(template([{ name: "a", mountPath: "/a" }, { name: "tmp", mountPath: "/tmp" }], [volume("a"), { name: "tmp", emptyDirs: [{}] }])),
        { bucket: "b", mountOptions: "", mountPath: "/a" },
    );
});

test("ere: cluster points both callers at in-cluster ERE and drops the Cloud Run ERE grants", async () => {
    const { input, byName, registrations } = await loadStack({ ...PHASE4, "antagonist-gke-apps:ere": "cluster" });
    for (const name of ["api", "worker"]) {
        const env = envOf(input(name, DEPLOYMENT));
        assert.equal(env.ERE_API_URL, "http://ere:8003");
        assert.equal(env.ERE_AUTH, "");
        assert.equal(env.RAG_API_URL, "http://rag:8001");
        assert.equal(byName(`${name}-invoke-cloudrun-ere`), undefined);
    }
    assert.equal(registrations.filter((r) => r.type === "gcp:cloudrunv2/serviceIamMember:ServiceIamMember").length, 0);
});

test("maxDailyJobs caps both callers below production's limit", async () => {
    const { input } = await loadStack({ "antagonist-gke-apps:maxDailyJobs": "5" });
    for (const name of ["api", "worker"]) assert.equal(envOf(input(name, DEPLOYMENT)).DISCUSSION_MAX_DAILY_JOBS, "5");
});

test("bounded daily allowance is identical on API and worker", async () => {
    const { input } = await loadStack({ "antagonist-gke-apps:dailyBudgetMultiplier": "2" });
    for (const name of ["api", "worker"]) assert.equal(envOf(input(name, DEPLOYMENT)).DISCUSSION_DAILY_BUDGET_MULTIPLIER, "2");
});

function plain(value) {
    if (value && typeof value === "object" && value["4dabf18193072939515e22adb298388d"]) return plain(value.value);
    return value;
}

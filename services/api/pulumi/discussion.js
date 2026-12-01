"use strict";

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const { createHash } = require("crypto");

// Optional resources have one owner, the API stack. Existing deployments create
// none of these until discussionInfrastructure is explicitly configured.
function createDiscussion({ project, region, settings, image, apiAccount, apis, providerSecrets, downstream, generationKey, logLevel }) {
    if (!settings.provision) return { apiEnvs: [], dependencies: [] };
    const required = ["firestore.googleapis.com", "cloudtasks.googleapis.com", "cloudscheduler.googleapis.com", "monitoring.googleapis.com", "iam.googleapis.com"]
        .map((service) => new gcp.projects.Service(`discussion-${service.split(".")[0]}`, { project, service, disableOnDestroy: false }));
    const dependencies = [...apis, ...required];
    const identityName = (suffix) => `${settings.prefix.slice(0, 24 - suffix.length)}-${createHash("sha256").update(settings.prefix).digest("hex").slice(0, 4)}-${suffix}`;
    if (settings.provider === "vertex") {
        dependencies.push(new gcp.projects.Service("discussion-vertex-api", { project: settings.vertexProject || project, service: "aiplatform.googleapis.com", disableOnDestroy: false }));
    }
    const workerAccount = new gcp.serviceaccount.Account("discussion-worker-account", {
        project, accountId: identityName("worker"), displayName: "Discussion stage worker",
    }, { dependsOn: dependencies });
    const taskAccount = new gcp.serviceaccount.Account("discussion-task-account", {
        project, accountId: identityName("tasks"), displayName: "Discussion task invoker",
    }, { dependsOn: dependencies });
    const schedulerAccount = new gcp.serviceaccount.Account("discussion-scheduler-account", {
        project, accountId: identityName("reconcile"), displayName: "Discussion reconciliation invoker",
    }, { dependsOn: dependencies });
    const database = new gcp.firestore.Database("discussion-database", {
        project, name: settings.database, locationId: region, type: "FIRESTORE_NATIVE",
        concurrencyMode: "PESSIMISTIC", deleteProtectionState: "DELETE_PROTECTION_ENABLED", deletionPolicy: "ABANDON",
    }, { dependsOn: dependencies, protect: true });
    const ttl = new gcp.firestore.Field("discussion-expiry", {
        project, database: database.name, collection: settings.collection, field: "expires_at", ttlConfig: {}, indexConfig: {},
    });
    // Large evidence/prompt fields are never queried. The document envelope is
    // bounded by runtime validation; exempt its payload from automatic indexing.
    const payloadIndex = new gcp.firestore.Field("discussion-payload-index", {
        project, database: database.name, collection: settings.collection, field: "payload", indexConfig: {},
    });
    const queue = new gcp.cloudtasks.Queue("discussion-queue", {
        project, location: region, name: settings.prefix,
        rateLimits: { maxConcurrentDispatches: settings.maxInstances, maxDispatchesPerSecond: 1 },
        retryConfig: { maxAttempts: settings.maxAttempts, maxRetryDuration: "3600s", minBackoff: "10s", maxBackoff: "120s", maxDoublings: 3 },
        stackdriverLoggingConfig: { samplingRatio: 1 },
    }, { dependsOn: dependencies, protect: true });
    const grants = [];
    if (settings.provider === "vertex") {
        grants.push(new gcp.projects.IAMMember("discussion-vertex-user", {
            project: settings.vertexProject || project, role: "roles/aiplatform.user", member: pulumi.interpolate`serviceAccount:${workerAccount.email}`,
        }));
    }
    for (const [name, account] of [["api", apiAccount], ["worker", workerAccount]]) {
        grants.push(new gcp.projects.IAMMember(`discussion-${name}-store`, {
            project, role: "roles/datastore.user", member: pulumi.interpolate`serviceAccount:${account.email}`,
            condition: { title: "discussion-database-only", expression: pulumi.interpolate`resource.name == "projects/${project}/databases/${database.name}"` },
        }));
        grants.push(new gcp.cloudtasks.QueueIamMember(`discussion-${name}-enqueue`, {
            project, location: region, name: queue.name, role: "roles/cloudtasks.enqueuer", member: pulumi.interpolate`serviceAccount:${account.email}`,
        }));
        grants.push(new gcp.serviceaccount.IAMMember(`discussion-${name}-act-as-task`, {
            serviceAccountId: taskAccount.name, role: "roles/iam.serviceAccountUser", member: pulumi.interpolate`serviceAccount:${account.email}`,
        }));
    }
    // Let the Cloud Tasks service agent mint OIDC tokens for the narrowly scoped
    // task invoker. The automatically provisioned serviceAgent role is retained.
    const projectInfo = gcp.organizations.getProjectOutput({ projectId: project });
    const taskServiceAgent = new gcp.projects.ServiceIdentity("discussion-tasks-service-agent", {
        project, service: "cloudtasks.googleapis.com",
    }, { dependsOn: required });
    grants.push(new gcp.projects.IAMMember("discussion-tasks-service-agent-role", {
        project, role: "roles/cloudtasks.serviceAgent", member: pulumi.interpolate`serviceAccount:${taskServiceAgent.email}`,
    }));
    grants.push(new gcp.serviceaccount.IAMMember("discussion-tasks-token", {
        serviceAccountId: taskAccount.name, role: "roles/iam.serviceAccountUser",
        member: pulumi.interpolate`serviceAccount:${taskServiceAgent.email}`,
    }, { dependsOn: required }));
    for (const [name, secret] of Object.entries(providerSecrets)) {
        grants.push(new gcp.secretmanager.SecretIamMember(`discussion-${name}-access`, {
            project, secretId: secret.secretId, role: "roles/secretmanager.secretAccessor", member: pulumi.interpolate`serviceAccount:${workerAccount.email}`,
        }));
    }
    for (const dependency of downstream) {
        if (!dependency.serviceName) continue;
        grants.push(new gcp.cloudrunv2.ServiceIamMember(`discussion-${dependency.name}-invoker`, {
            project: dependency.project, location: dependency.region, name: dependency.serviceName,
            role: "roles/run.invoker", member: pulumi.interpolate`serviceAccount:${workerAccount.email}`,
        }));
    }
    /** @type {import("@pulumi/gcp/types/input").cloudrunv2.ServiceTemplateContainerEnv[]} */
    const generationEnvs = [
        { name: "DISCUSSION_GENERATION_PROVIDER", value: settings.provider },
        { name: "DISCUSSION_GENERATION_BASE_URL", value: settings.baseUrl },
        { name: "DISCUSSION_GENERATION_MODEL", value: settings.model },
        { name: "DISCUSSION_VERTEX_PROJECT", value: settings.vertexProject || project },
        { name: "DISCUSSION_VERTEX_LOCATION", value: settings.vertexLocation },
        { name: "DISCUSSION_GENERATION_TIMEOUT", value: String(settings.generationSeconds) },
        { name: "DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS", value: String(settings.maxOutputTokens) },
        { name: "DISCUSSION_GENERATION_CONTEXT_TOKENS", value: String(settings.contextTokens) },
    ];
    if ((settings.synthesis || settings.preparation || settings.claimPreparation) && settings.provider === "openai_compatible") {
        if (!generationKey) throw new Error("Enabled hosted synthesis requires discussionGenerationApiKey as a Pulumi secret.");
        const secret = new gcp.secretmanager.Secret("discussion-generation-key", {
            project, secretId: `${settings.prefix}-generation-key`, replication: { auto: {} },
        }, { dependsOn: dependencies });
        const version = new gcp.secretmanager.SecretVersion("discussion-generation-key-version", { secret: secret.id, secretData: generationKey });
        grants.push(new gcp.secretmanager.SecretIamMember("discussion-generation-key-access", {
            project, secretId: secret.secretId, role: "roles/secretmanager.secretAccessor", member: pulumi.interpolate`serviceAccount:${workerAccount.email}`,
        }));
        generationEnvs.push({ name: "DISCUSSION_GENERATION_API_KEY", valueSource: { secretKeyRef: { secret: secret.secretId, version: version.version } } });
    }
    const commonEnvs = [
        { name: "DISCUSSION_ENABLED", value: String(settings.enabled) },
        { name: "DISCUSSION_SYNTHESIS_ENABLED", value: String(settings.synthesis) },
        { name: "DISCUSSION_PREPARATION_ENABLED", value: String(settings.preparation ?? false) },
        { name: "CLAIM_PREPARATION_ENABLED", value: String(settings.claimPreparation ?? false) },
        { name: "PHASE5_REPORTS_ENABLED", value: String(settings.caseReports ?? false) },
        { name: "CLAIM_ASSESSMENT_ENABLED", value: String(settings.claimAssessment ?? false) },
        { name: "DISCUSSION_PREPARATION_GENERATION_CALLS", value: String(settings.preparationGenerationCalls ?? 8) },
        { name: "DISCUSSION_STORE", value: "firestore" },
        { name: "DISCUSSION_PROJECT_ID", value: project },
        { name: "DISCUSSION_FIRESTORE_DATABASE", value: database.name },
        { name: "DISCUSSION_FIRESTORE_COLLECTION", value: settings.collection },
        { name: "DISCUSSION_QUEUE_PROJECT", value: project },
        { name: "DISCUSSION_QUEUE_LOCATION", value: region },
        { name: "DISCUSSION_QUEUE_NAME", value: queue.name },
        { name: "DISCUSSION_TASK_SERVICE_ACCOUNT", value: taskAccount.email },
        { name: "DISCUSSION_RECONCILER_SERVICE_ACCOUNT", value: schedulerAccount.email },
        { name: "DISCUSSION_STAGE_TIMEOUT_SECONDS", value: String(settings.stageSeconds) },
        { name: "DISCUSSION_RETENTION_SECONDS", value: String(settings.retentionSeconds) },
        { name: "DISCUSSION_MAX_ACTIVE_JOBS", value: String(settings.maxActiveJobs) },
        { name: "DISCUSSION_MAX_DAILY_JOBS", value: String(settings.maxDailyJobs) },
        { name: "DISCUSSION_MAX_ATTEMPTS", value: String(settings.maxAttempts) },
        { name: "DISCUSSION_JOB_TIMEOUT_SECONDS", value: String(settings.jobSeconds) },
        { name: "DISCUSSION_LEASE_SECONDS", value: String(settings.leaseSeconds) },
        { name: "DISCUSSION_DISPATCH_ENABLED", value: String(settings.dispatchEnabled) },
        { name: "DISCUSSION_RELEASE_ID", value: image },
    ];
    // A deterministic default run.app URI avoids a worker self-reference cycle.
    // Cloud Run v2 also exposes this URI on the service after creation.
    const workerUrl = pulumi.interpolate`https://${settings.prefix}-${projectInfo.number}.${region}.run.app`;
    const worker = new gcp.cloudrunv2.Service("discussion-worker", {
        project, location: region, name: settings.prefix, ingress: "INGRESS_TRAFFIC_ALL", deletionProtection: true,
        customAudiences: [workerUrl],
        template: {
            serviceAccount: workerAccount.email, timeout: `${settings.stageSeconds + 60}s`,
            maxInstanceRequestConcurrency: 1,
            scaling: { minInstanceCount: 0, maxInstanceCount: settings.maxInstances },
            containers: [{
                image, ports: { containerPort: 8000 },
                commands: ["python"], args: ["-m", "uvicorn", "antagonist_api.discussion_worker:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"],
                resources: { limits: { cpu: settings.cpu, memory: settings.memory } },
                envs: [
                    ...commonEnvs, ...generationEnvs, { name: "DISCUSSION_WORKER_URL", value: workerUrl }, { name: "LOG_LEVEL", value: logLevel },
                    ...Object.values(providerSecrets).map((secret) => secret.env),
                    ...downstream.flatMap((dependency) => dependency.envs),
                ],
                startupProbe: { httpGet: { path: "/health", port: 8000 }, periodSeconds: 5, timeoutSeconds: 3, failureThreshold: 12 },
                livenessProbe: { httpGet: { path: "/health", port: 8000 }, periodSeconds: 30, timeoutSeconds: 5, failureThreshold: 3 },
            }],
        },
    }, { dependsOn: [...dependencies, ...grants, ttl, payloadIndex] });
    /** @type {[string, import("@pulumi/gcp").serviceaccount.Account][]} */
    const invokerAccounts = [["task", taskAccount], ["scheduler", schedulerAccount]];
    for (const [name, account] of invokerAccounts) {
        grants.push(new gcp.cloudrunv2.ServiceIamMember(`discussion-${name}-invoke-worker`, {
            project, location: region, name: worker.name, role: "roles/run.invoker", member: pulumi.interpolate`serviceAccount:${account.email}`,
        }));
    }
    const scheduler = new gcp.cloudscheduler.Job("discussion-reconcile", {
        project, region, name: `${settings.prefix}-reconcile`, schedule: "* * * * *", timeZone: "Etc/UTC",
        paused: settings.reconcilerPaused, attemptDeadline: "60s", retryConfig: { retryCount: 1, minBackoffDuration: "10s", maxBackoffDuration: "30s" },
        httpTarget: { uri: pulumi.interpolate`${worker.uri}/internal/discussions/reconcile`, httpMethod: "POST",
            headers: { "Content-Type": "application/json" }, body: Buffer.from("{}").toString("base64"),
            oidcToken: { serviceAccountEmail: schedulerAccount.email, audience: workerUrl },
        },
    }, { dependsOn: [...dependencies, ...grants] });
    const dashboard = new gcp.monitoring.Dashboard("discussion-dashboard", {
        project, dashboardJson: pulumi.all({ queueName: queue.name, workerName: worker.name }).apply(({ queueName, workerName }) => JSON.stringify({
            displayName: `${settings.prefix} operations`, gridLayout: { columns: "2", widgets: [
                { title: "Queued stages", xyChart: { dataSets: [{ timeSeriesQuery: { timeSeriesFilter: {
                    filter: `metric.type="cloudtasks.googleapis.com/queue/depth" resource.type="cloud_tasks_queue" resource.labels.queue_id="${queueName}"`,
                    aggregation: { alignmentPeriod: "60s", perSeriesAligner: "ALIGN_MAX" },
                } } }] } },
                { title: "Worker requests by response", xyChart: { dataSets: [{ timeSeriesQuery: { timeSeriesFilter: {
                    filter: `metric.type="run.googleapis.com/request_count" resource.type="cloud_run_revision" resource.labels.service_name="${workerName}"`,
                    aggregation: { alignmentPeriod: "60s", perSeriesAligner: "ALIGN_RATE" },
                } } }] } },
            ] },
        })),
    }, { dependsOn: dependencies });
    // Reuse operator-selected channels. No channel or recipient is created here.
    // These are infrastructure symptoms, not semantic-quality or completed-job SLOs.
    const alerts = [];
    if (settings.notificationChannels.length) {
        for (const channel of settings.notificationChannels) {
            if (!channel.startsWith(`projects/${project}/notificationChannels/`)) {
                throw new Error("Discussion notification channels must belong to the existing stack project.");
            }
        }
        const notification = {
            project, enabled: settings.alertsEnabled, combiner: "OR", notificationChannels: settings.notificationChannels,
            alertStrategy: { autoClose: "1800s" }, userLabels: { component: "discussion" },
        };
        alerts.push(new gcp.monitoring.AlertPolicy("discussion-dispatch-delay", {
            ...notification, displayName: `${settings.prefix}: dispatched stages delayed`,
            documentation: { mimeType: "text/markdown", content: "Cloud Tasks scheduled-to-dispatch delay P95 exceeded 5 minutes for 10 minutes. Inspect queue state, worker IAM and errors, then reconcile durable jobs. Pause this policy during intentional queue maintenance. This does not detect an idle queue that never dispatches; inspect durable outbox/leases as described in the Discussion operations runbook." },
            conditions: [{ displayName: "P95 attempt delay above 300000 milliseconds for 10 minutes", conditionThreshold: {
                filter: pulumi.interpolate`metric.type="cloudtasks.googleapis.com/queue/task_attempt_delays" resource.type="cloud_tasks_queue" resource.labels.queue_id="${queue.name}" resource.labels.location="${region}"`,
                comparison: "COMPARISON_GT", thresholdValue: 300000, duration: "600s", evaluationMissingData: "EVALUATION_MISSING_DATA_INACTIVE",
                aggregations: [{ alignmentPeriod: "60s", perSeriesAligner: "ALIGN_PERCENTILE_95", crossSeriesReducer: "REDUCE_MAX" }], trigger: { count: 1 },
            } }],
        }, { dependsOn: dependencies }));
        alerts.push(new gcp.monitoring.AlertPolicy("discussion-worker-errors", {
            ...notification, displayName: `${settings.prefix}: repeated worker server errors`,
            documentation: { mimeType: "text/markdown", content: "More than two worker HTTP 5xx responses in a five-minute alignment window. Inspect structured request/stage reason codes without exporting source text. Disable admissions and dispatch if retries threaten the finite provider budget; preserve Firestore documents and image digests for recovery. Successful HTTP responses can contain unavailable/partial stages, so review job outcomes separately." },
            conditions: [{ displayName: "More than two HTTP 5xx responses in five minutes", conditionThreshold: {
                filter: pulumi.interpolate`metric.type="run.googleapis.com/request_count" resource.type="cloud_run_revision" resource.labels.service_name="${worker.name}" resource.labels.location="${region}" metric.labels.response_code_class="5xx"`,
                comparison: "COMPARISON_GT", thresholdValue: 2, duration: "0s",
                aggregations: [{ alignmentPeriod: "300s", perSeriesAligner: "ALIGN_SUM", crossSeriesReducer: "REDUCE_SUM" }], trigger: { count: 1 },
            } }],
        }, { dependsOn: dependencies }));
    }
    return {
        apiEnvs: [...commonEnvs, ...generationEnvs.filter((env) => env.name !== "DISCUSSION_GENERATION_API_KEY"), { name: "DISCUSSION_WORKER_URL", value: workerUrl }],
        dependencies: [database, queue, ...grants], worker, queue, database, scheduler, dashboard, alerts,
    };
}

module.exports = { createDiscussion };

"use strict";
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");

// These policies follow the GKE queue and Kubernetes logs, not Cloud Run metrics.
function createMonitoring({ project, region, cluster, namespace, queue, settings }) {
    if (!settings.enabled) return [];
    if (!settings.channels.length || settings.channels.some((c) => !c.startsWith(`projects/${project}/notificationChannels/`))) {
        throw new pulumi.RunError("Enabled GKE alerts require notificationChannels in this project.");
    }
    const common = {
        project, enabled: true, combiner: "OR", notificationChannels: settings.channels,
        userLabels: { application: "antagonist", platform: "gke" },
        alertStrategy: { autoClose: "1800s" },
    };
    const delay = new gcp.monitoring.AlertPolicy("gke-dispatch-delay", {
        ...common, displayName: "Antagonist GKE: dispatched stages delayed",
        documentation: { mimeType: "text/markdown", content: "P95 Cloud Tasks scheduled-to-dispatch delay exceeds five minutes for ten minutes. Check the GKE queue, worker readiness, task OIDC and reconciliation. This detects delayed dispatches, not an idle queue that never dispatches. See infra/runbooks/gke-alerts.md." },
        conditions: [{ displayName: "P95 dispatch delay above five minutes", conditionThreshold: {
            filter: pulumi.interpolate`metric.type="cloudtasks.googleapis.com/queue/task_attempt_delays" resource.type="cloud_tasks_queue" resource.labels.project_id="${project}" resource.labels.queue_id="${queue.name}" resource.labels.location="${region}"`,
            comparison: "COMPARISON_GT", thresholdValue: 300000, duration: "600s",
            evaluationMissingData: "EVALUATION_MISSING_DATA_INACTIVE",
            aggregations: [{ alignmentPeriod: "60s", perSeriesAligner: "ALIGN_PERCENTILE_95", crossSeriesReducer: "REDUCE_MAX" }],
            trigger: { count: 1 },
        } }],
    });
    const errors = new gcp.monitoring.AlertPolicy("gke-service-errors", {
        ...common, displayName: "Antagonist GKE: API or worker errors",
        alertStrategy: { autoClose: "1800s", notificationRateLimit: { period: "300s" } },
        documentation: { mimeType: "text/markdown", content: "An ERROR log occurred in the GKE API or worker. Inspect the correlation ID and reason code, then check saved job outcomes. No request text is copied into this alert. This is an infrastructure symptom, not a semantic-quality measurement. See infra/runbooks/gke-alerts.md." },
        conditions: [{ displayName: "API or worker ERROR log", conditionMatchedLog: {
            filter: pulumi.interpolate`resource.type="k8s_container" resource.labels.project_id="${project}" resource.labels.cluster_name="${cluster}" resource.labels.namespace_name="${namespace}" (resource.labels.container_name="api" OR resource.labels.container_name="worker") severity>=ERROR`,
        } }],
    });
    return [delay, errors];
}
module.exports = { createMonitoring };

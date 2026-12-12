"use strict";

// The GKE path's own Discussion resources, mirroring the API stack's
// (services/api/pulumi/discussion.js) under new names. GKE test jobs never
// touch production's database, queue, limits or reconciler, and each
// reconciler only ever dispatches to its own worker.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const { googleAccount } = require("./identity");

function createDiscussion({ project, region, settings, collection, maxAttempts, workerUrl, api, worker, vertexProject }) {
    const database = new gcp.firestore.Database("discussion-database", {
        project,
        name: settings.database,
        locationId: region,
        type: "FIRESTORE_NATIVE",
        concurrencyMode: "PESSIMISTIC",
        // Test data only: a teardown deletes it.
        deleteProtectionState: "DELETE_PROTECTION_DISABLED",
        deletionPolicy: "DELETE",
    });
    const ttl = new gcp.firestore.Field("discussion-expiry", {
        project, database: database.name, collection, field: "expires_at", ttlConfig: {}, indexConfig: {},
    });
    const payloadIndex = new gcp.firestore.Field("discussion-payload-index", {
        project, database: database.name, collection, field: "payload", indexConfig: {},
    });
    const queue = new gcp.cloudtasks.Queue("discussion-queue", {
        project,
        location: region,
        name: settings.queue,
        rateLimits: { maxConcurrentDispatches: settings.maxDispatches, maxDispatchesPerSecond: 1 },
        retryConfig: { maxAttempts, maxRetryDuration: "3600s", minBackoff: "10s", maxBackoff: "120s", maxDoublings: 3 },
        stackdriverLoggingConfig: { samplingRatio: 1 },
    });

    const tasks = googleAccount(project, "tasks", settings.taskAccountId, "GKE Discussion task invoker");
    const reconciler = googleAccount(project, "reconciler", settings.reconcilerAccountId, "GKE Discussion reconciliation invoker");

    // Added members only; every grant names a new account or a new resource.
    const grants = [];
    for (const [name, account] of [["api", api], ["worker", worker]]) {
        grants.push(new gcp.projects.IAMMember(`${name}-discussion-store`, {
            project,
            role: "roles/datastore.user",
            member: account.member,
            condition: {
                title: "gke-discussion-database-only",
                expression: pulumi.interpolate`resource.name == "projects/${project}/databases/${database.name}"`,
            },
        }));
        grants.push(new gcp.cloudtasks.QueueIamMember(`${name}-discussion-enqueue`, {
            project, location: region, name: queue.name, role: "roles/cloudtasks.enqueuer", member: account.member,
        }));
        grants.push(new gcp.serviceaccount.IAMMember(`${name}-act-as-tasks`, {
            serviceAccountId: tasks.account.name, role: "roles/iam.serviceAccountUser", member: account.member,
        }));
    }
    grants.push(new gcp.projects.IAMMember("worker-vertex-user", {
        project: vertexProject, role: "roles/aiplatform.user", member: worker.member,
    }));
    // The Cloud Tasks service agent mints the OIDC tokens for the task account,
    // as it does for production's.
    const projectNumber = gcp.organizations.getProjectOutput({ projectId: project }).number;
    grants.push(new gcp.serviceaccount.IAMMember("tasks-agent-act-as", {
        serviceAccountId: tasks.account.name,
        role: "roles/iam.serviceAccountUser",
        member: pulumi.interpolate`serviceAccount:service-${projectNumber}@gcp-sa-cloudtasks.iam.gserviceaccount.com`,
    }));

    const scheduler = new gcp.cloudscheduler.Job("discussion-reconcile", {
        project,
        region,
        name: settings.reconcilerJob,
        schedule: "* * * * *",
        timeZone: "Etc/UTC",
        paused: settings.reconcilerPaused,
        attemptDeadline: "60s",
        retryConfig: { retryCount: 1, minBackoffDuration: "10s", maxBackoffDuration: "30s" },
        httpTarget: {
            uri: pulumi.interpolate`${workerUrl}/internal/discussions/reconcile`,
            httpMethod: "POST",
            headers: { "Content-Type": "application/json" },
            body: Buffer.from("{}").toString("base64"),
            oidcToken: { serviceAccountEmail: reconciler.account.email, audience: workerUrl },
        },
    }, { dependsOn: grants });

    return { database, ttl, payloadIndex, queue, tasks, reconciler, scheduler, grants };
}

module.exports = { createDiscussion };

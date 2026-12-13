"use strict";

// One HTTP workload: a Secret for its provider keys, a Deployment, a ClusterIP
// Service and, when the replica count may vary, a CPU autoscaler. Shared by the
// API, the Discussion worker, RAG and ERE.

const pulumi = require("@pulumi/pulumi");
const k8s = require("@pulumi/kubernetes");

// Allow a minute for Gateway routing changes on both arrival and departure.
// On departure this is in addition to the backend connection drain.
const GATEWAY_PROPAGATION_SECONDS = 60;

function createWorkload({
    namespace, provider, name, image, command, args, env, extraEnv = [], stringData, secretVersions, account,
    volumes, volumeMounts, podAnnotations = {}, dependsOn = [], settings,
}) {
    const labels = { app: name, "app.kubernetes.io/part-of": "the-antagonist" };
    const opts = { provider };
    const secretName = `${name}-env`;

    const secret = new k8s.core.v1.Secret(
        secretName,
        { metadata: { name: secretName, namespace }, type: "Opaque", stringData },
        opts,
    );

    // HTTP when the workload has a health path, else a TCP connect (RAG opens
    // its port only once its models are loaded). A ready path, when set, takes
    // the startup and readiness probes; liveness keeps the health path.
    const probe = (path, extra) => ({
        ...(path ? { httpGet: { path, port: settings.port } } : { tcpSocket: { port: settings.port } }),
        timeoutSeconds: 5,
        ...extra,
    });
    const readyPath = settings.readyPath || settings.healthPath;
    const startup = settings.startup || { periodSeconds: 5, failureThreshold: 24 };
    const fixed = settings.minReplicas === settings.maxReplicas;
    const lifecycle = settings.drainSeconds
        ? { preStop: { sleep: { seconds: settings.drainSeconds + GATEWAY_PROPAGATION_SECONDS } } }
        : undefined;
    const requests = {
        cpu: settings.cpu,
        memory: settings.memory,
        ...(settings.ephemeralStorage ? { "ephemeral-storage": settings.ephemeralStorage } : {}),
    };

    const deployment = new k8s.apps.v1.Deployment(
        name,
        {
            metadata: { name, namespace, labels },
            spec: {
                ...(fixed ? { replicas: settings.minReplicas } : {}),
                selector: { matchLabels: { app: name } },
                // Pod readiness can precede the first request routed by the
                // Gateway. Keep the old replica available during this overlap.
                ...(lifecycle ? { minReadySeconds: GATEWAY_PROPAGATION_SECONDS } : {}),
                strategy: { type: "RollingUpdate", rollingUpdate: { maxUnavailable: 0, maxSurge: 1 } },
                template: {
                    metadata: {
                        labels,
                        // A new key version rolls the pods.
                        annotations: { ...podAnnotations, "antagonist/secret-versions": secretVersions },
                    },
                    spec: {
                        // No service-link env vars; see rag.js.
                        enableServiceLinks: false,
                        serviceAccountName: account.kubernetes.metadata.name,
                        terminationGracePeriodSeconds: settings.gracePeriodSeconds,
                        volumes,
                        containers: [
                            {
                                name,
                                image,
                                command,
                                args,
                                ports: [{ name: "http", containerPort: settings.port }],
                                env: extraEnv.length ? pulumi.output(env).apply((list) => [...list, ...extraEnv]) : env,
                                // Autopilot sets limits equal to requests.
                                resources: { requests },
                                volumeMounts,
                                lifecycle,
                                startupProbe: probe(readyPath, startup),
                                readinessProbe: probe(readyPath, { periodSeconds: 10, failureThreshold: 3 }),
                                livenessProbe: probe(settings.healthPath, { periodSeconds: 30, failureThreshold: 3 }),
                            },
                        ],
                    },
                },
            },
        },
        {
            ...opts, dependsOn: [secret, account.binding, ...dependsOn],
            // Model synchronization owns only this annotation, not images or env.
            ...(name === "rag" ? { ignoreChanges: ['spec.template.metadata.annotations["antagonist/model-manifest"]'] } : {}),
        },
    );

    const service = new k8s.core.v1.Service(
        name,
        {
            metadata: { name, namespace, labels },
            spec: {
                type: "ClusterIP",
                selector: { app: name },
                ports: [{ name: "http", port: settings.port, targetPort: settings.port }],
            },
        },
        opts,
    );

    const autoscaler = fixed ? undefined : new k8s.autoscaling.v2.HorizontalPodAutoscaler(
        name,
        {
            metadata: { name, namespace },
            spec: {
                scaleTargetRef: { apiVersion: "apps/v1", kind: "Deployment", name },
                minReplicas: settings.minReplicas,
                maxReplicas: settings.maxReplicas,
                metrics: [{ type: "Resource", resource: { name: "cpu", target: { type: "Utilization", averageUtilization: 70 } } }],
                // Slow scale-down, so a pod finishing a long request is not cut off.
                behavior: { scaleDown: { stabilizationWindowSeconds: settings.scaleDownSeconds } },
            },
        },
        { ...opts, dependsOn: [deployment] },
    );

    return {
        name,
        serviceName: name,
        port: settings.port,
        healthPath: settings.healthPath,
        timeoutSeconds: settings.timeoutSeconds,
        drainSeconds: settings.drainSeconds,
        secret,
        deployment,
        service,
        autoscaler,
        account,
    };
}

module.exports = { createWorkload };

"use strict";

// Public HTTPS entry for the GKE API and worker: one global static IP, one
// hostname, one Google-managed certificate and one Gateway. `/internal/` goes
// to the worker (Cloud Tasks and Cloud Scheduler), everything else to the API.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const k8s = require("@pulumi/kubernetes");

// A free DNS name, <name>.endpoints.<project>.cloud.goog, whose A record Cloud
// Endpoints serves. Used when no hostname is configured.
function endpointsName(project, name) {
    return `${name}.endpoints.${project}.cloud.goog`;
}

function endpointsDns({ project, hostname, address }) {
    const openapi = pulumi.interpolate`swagger: "2.0"
info:
  title: The Antagonist GKE copy DNS
  description: DNS name only; no API management.
  version: "1.0.0"
host: "${hostname}"
x-google-endpoints:
- name: "${hostname}"
  target: "${address.address}"
paths: {}
`;
    return new gcp.endpoints.Service("gateway-dns", { project, serviceName: hostname, openapiConfig: openapi });
}

function createGateway({ project, namespace, provider, settings, hostname, api, worker }) {
    const address = new gcp.compute.GlobalAddress("gateway-ip", {
        project,
        name: settings.addressName,
        addressType: "EXTERNAL",
        ipVersion: "IPV4",
        description: "The Antagonist GKE copy: Gateway address",
    });
    const dns = settings.hostname ? undefined : endpointsDns({ project, hostname, address });

    // Auto-named, so a hostname change creates the new certificate before the
    // Gateway lets go of the old one.
    const certificate = new gcp.compute.ManagedSslCertificate("gateway-cert", {
        project,
        managed: { domains: [hostname] },
        description: "The Antagonist GKE copy: Google-managed certificate",
    });

    const opts = { provider };
    const gateway = new k8s.apiextensions.CustomResource(
        "gateway",
        {
            apiVersion: "gateway.networking.k8s.io/v1",
            kind: "Gateway",
            metadata: { name: "public", namespace },
            spec: {
                gatewayClassName: "gke-l7-global-external-managed",
                addresses: [{ type: "NamedAddress", value: address.name }],
                listeners: [
                    {
                        name: "https",
                        protocol: "HTTPS",
                        port: 443,
                        hostname,
                        tls: { mode: "Terminate", options: { "networking.gke.io/pre-shared-certs": certificate.name } },
                        allowedRoutes: { namespaces: { from: "Same" } },
                    },
                ],
            },
        },
        opts,
    );

    const route = new k8s.apiextensions.CustomResource(
        "route",
        {
            apiVersion: "gateway.networking.k8s.io/v1",
            kind: "HTTPRoute",
            metadata: { name: "public", namespace },
            spec: {
                parentRefs: [{ name: "public" }],
                hostnames: [hostname],
                rules: [
                    {
                        matches: [{ path: { type: "PathPrefix", value: "/internal/" } }],
                        backendRefs: [{ name: worker.serviceName, port: worker.port }],
                    },
                    {
                        matches: [{ path: { type: "PathPrefix", value: "/" } }],
                        backendRefs: [{ name: api.serviceName, port: api.port }],
                    },
                ],
            },
        },
        { ...opts, dependsOn: [gateway, api.service, worker.service] },
    );

    // The load balancer's default 30 s would cut off analyses and stages.
    const policies = [];
    for (const target of [api, worker]) {
        policies.push(
            new k8s.apiextensions.CustomResource(
                `${target.name}-backend-policy`,
                {
                    apiVersion: "networking.gke.io/v1",
                    kind: "GCPBackendPolicy",
                    metadata: { name: target.name, namespace },
                    spec: {
                        default: {
                            timeoutSec: target.timeoutSeconds,
                            connectionDraining: { drainingTimeoutSec: target.drainSeconds },
                            logging: { enabled: true, sampleRate: 1000000 },
                        },
                        targetRef: { group: "", kind: "Service", name: target.serviceName },
                    },
                },
                { ...opts, dependsOn: [target.service] },
            ),
            new k8s.apiextensions.CustomResource(
                `${target.name}-health-policy`,
                {
                    apiVersion: "networking.gke.io/v1",
                    kind: "HealthCheckPolicy",
                    metadata: { name: target.name, namespace },
                    spec: {
                        default: {
                            checkIntervalSec: 15,
                            timeoutSec: 5,
                            healthyThreshold: 1,
                            unhealthyThreshold: 3,
                            config: { type: "HTTP", httpHealthCheck: { port: target.port, requestPath: target.healthPath } },
                        },
                        targetRef: { group: "", kind: "Service", name: target.serviceName },
                    },
                },
                { ...opts, dependsOn: [target.service] },
            ),
        );
    }

    return { address, dns, certificate, gateway, route, policies };
}

module.exports = { createGateway, endpointsName };

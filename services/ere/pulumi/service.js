"use strict";

// The private ERE Cloud Run service. It reads FRED_API_KEY from Secret Manager
// and is ready only when that key is configured.

const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const dockerBuild = require("@pulumi/docker-build");

function createService({ project, region, repoRoot, apis, registry, settings }) {
    // ---- Image -----------------------------------------------------------------
    const imageName = pulumi.interpolate`${registry.prefix}/ere`;
    const image = new dockerBuild.Image("ere-image", {
        context: { location: repoRoot },
        dockerfile: { location: path.join(repoRoot, "services", "ere", "Dockerfile") },
        target: "runtime",
        platforms: [dockerBuild.Platform.Linux_amd64],
        push: true,
        tags: [pulumi.interpolate`${imageName}:latest`],
        registries: registry.credentials,
    });
    // Deploy by digest so every new image rolls out a new Cloud Run revision.
    const imageRef = pulumi.interpolate`${imageName}@${image.digest}`;

    // ---- Runtime identity --------------------------------------------------------
    const account = new gcp.serviceaccount.Account("ere-runtime", {
        project,
        accountId: `${settings.serviceName}-run`.slice(0, 30),
        displayName: "The Antagonist ERE (Cloud Run runtime)",
    });

    // Non-authoritative: never removes the API runtime's access to the same secret.
    const fredReader = new gcp.secretmanager.SecretIamMember("ere-runtime-fred-key-access", {
        project,
        secretId: settings.fredSecretId,
        role: "roles/secretmanager.secretAccessor",
        member: pulumi.interpolate`serviceAccount:${account.email}`,
    }, { dependsOn: apis });

    // ---- Cloud Run service -------------------------------------------------------
    // /api/v2/ready checks configuration only; it does not contact FRED.
    const readyProbe = { httpGet: { path: "/api/v2/ready", port: 8003 } };
    const healthProbe = { httpGet: { path: "/api/v1/health", port: 8003 } };

    const service = new gcp.cloudrunv2.Service(
        "ere",
        {
            project,
            name: settings.serviceName,
            location: region,
            ingress: "INGRESS_TRAFFIC_ALL",
            deletionProtection: false,
            template: {
                serviceAccount: account.email,
                timeout: settings.requestTimeout,
                scaling: { minInstanceCount: settings.minInstances, maxInstanceCount: settings.maxInstances },
                containers: [
                    {
                        image: imageRef,
                        ports: { containerPort: 8003 },
                        resources: { limits: { cpu: settings.cpu, memory: settings.memory } },
                        envs: [
                            { name: "LOG_LEVEL", value: settings.logLevel },
                            {
                                name: "FRED_API_KEY",
                                valueSource: { secretKeyRef: { secret: settings.fredSecretId, version: "latest" } },
                            },
                            ...(settings.acquisitionTimeoutSeconds !== undefined ? [{
                                name: "ERE_ACQUISITION_TIMEOUT_SECONDS",
                                value: String(settings.acquisitionTimeoutSeconds),
                            }] : []),
                        ],
                        startupProbe: {
                            ...readyProbe,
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
        { dependsOn: [...apis, fredReader] },
    );

    // Invocation access: the API stack adds a non-authoritative
    // ServiceIamMember (roles/run.invoker) for its runtime service account. Do
    // not add a ServiceIamPolicy/ServiceIamBinding here; it would remove that grant.

    return { service, imageRef, account };
}

module.exports = { createService };

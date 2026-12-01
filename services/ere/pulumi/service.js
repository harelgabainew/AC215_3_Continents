"use strict";

// The private ERE Cloud Run service. The bundle comes from exactly one source:
// a pipeline run in this stack's bucket mounted read-only (`bundleRun`), or a
// local directory baked into the image (`bundlePath`). The loader verifies
// hashes at startup either way, and readiness gates traffic on it.

const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const dockerBuild = require("@pulumi/docker-build");

const BUNDLE_FILES = ["manifest.json", "profile.json", "report.json"];
const BUNDLE_DIR = "/app/ere-bundle";

// The local bundle is gitignored and excluded from the main Docker context, so
// it is passed as a separate named context. Fail before any cloud change if it
// is absent; the service would otherwise start with readiness false.
function checkLocalBundle(bundlePath) {
    const howTo =
        "Point `bundlePath` at a directory with manifest.json, profile.json and report.json, " +
        "or deploy from a pipeline run with `bundleRun` (see services/ere/pulumi/README.md).";
    if (!fs.existsSync(bundlePath) || !fs.statSync(bundlePath).isDirectory()) {
        throw new pulumi.RunError(`ERE bundle directory not found: ${bundlePath}. ${howTo}`);
    }
    // The loader accepts only regular files; Docker COPY would keep symlinks.
    const missing = BUNDLE_FILES.filter((name) => {
        const file = path.join(bundlePath, name);
        return !fs.existsSync(file) || !fs.lstatSync(file).isFile();
    });
    if (missing.length > 0) {
        throw new pulumi.RunError(`ERE bundle ${bundlePath} lacks regular file(s): ${missing.join(", ")}. ${howTo}`);
    }
    // Hash the served files so a changed bundle always rebuilds the image.
    const hash = crypto.createHash("sha256");
    for (const name of BUNDLE_FILES) {
        hash.update(`${name}\0`).update(fs.readFileSync(path.join(bundlePath, name)));
    }
    return hash.digest("hex");
}

function createService({ project, region, repoRoot, apis, registry, bundle, settings, fredSecret }) {
    const gcsBundle = bundle.kind === "gcs";
    const bundleSha256 = gcsBundle ? null : checkLocalBundle(bundle.path);

    // ---- Image -----------------------------------------------------------------
    // GCS mode serves the plain `runtime` target; the mount supplies the bundle.
    const imageName = pulumi.interpolate`${registry.prefix}/ere`;
    const image = new dockerBuild.Image("ere-image", {
        context: gcsBundle
            ? { location: repoRoot }
            : { location: repoRoot, named: { "ere-bundle": { location: bundle.path } } },
        dockerfile: { location: path.join(repoRoot, "services", "ere", "Dockerfile") },
        target: gcsBundle ? "runtime" : "cloudrun",
        platforms: [dockerBuild.Platform.Linux_amd64],
        labels: gcsBundle
            ? { "org.the-antagonist.ere.bundle-source": "gcs-mount" }
            : { "org.the-antagonist.ere.bundle-sha256": bundleSha256 },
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

    // Bucket-level read for the mount, so keep that bucket limited to ERE data.
    const bundleReaders = gcsBundle
        ? [
              new gcp.storage.BucketIAMMember("ere-bundle-reader", {
                  bucket: bundle.bucket,
                  role: "roles/storage.objectViewer",
                  member: pulumi.interpolate`serviceAccount:${account.email}`,
              }),
          ]
        : [];
    const fredReaders = settings.onDemand
        ? [new gcp.secretmanager.SecretIamMember("ere-runtime-fred-key-access", {
            project,
            secretId: fredSecret.secretId,
            role: "roles/secretmanager.secretAccessor",
            member: pulumi.interpolate`serviceAccount:${account.email}`,
        }, { dependsOn: fredSecret.dependsOn })]
        : [];

    // ---- Cloud Run service -------------------------------------------------------
    // Readiness is false without a validated bundle, so such a revision never
    // becomes ready and never receives traffic.
    const readyProbe = { httpGet: { path: settings.modelContext ? "/api/v3/ready" : settings.onDemand ? "/api/v2/ready" : "/api/v1/ready", port: 8003 } };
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
                ...(gcsBundle
                    ? {
                          // Cloud Storage volume mounts require the second-generation environment.
                          executionEnvironment: "EXECUTION_ENVIRONMENT_GEN2",
                          volumes: [
                              {
                                  name: "ere-bundle",
                                  gcs: {
                                      bucket: bundle.bucket,
                                      readOnly: true,
                                      mountOptions: [pulumi.interpolate`only-dir=${bundle.prefix}`],
                                  },
                              },
                          ],
                      }
                    : {}),
                containers: [
                    {
                        image: imageRef,
                        ports: { containerPort: 8003 },
                        resources: { limits: { cpu: settings.cpu, memory: settings.memory } },
                        envs: [
                            { name: "ERE_ARTIFACT_DIR", value: BUNDLE_DIR },
                            { name: "LOG_LEVEL", value: settings.logLevel },
                            ...(settings.onDemand ? [{
                                name: "FRED_API_KEY",
                                valueSource: { secretKeyRef: { secret: fredSecret.secretId, version: "latest" } },
                            }] : []),
                            ...(settings.onDemand && settings.acquisitionTimeoutSeconds !== undefined ? [{
                                name: "ERE_ACQUISITION_TIMEOUT_SECONDS",
                                value: String(settings.acquisitionTimeoutSeconds),
                            }] : []),
                        ],
                        ...(gcsBundle ? { volumeMounts: [{ name: "ere-bundle", mountPath: BUNDLE_DIR }] } : {}),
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
        { dependsOn: [...apis, ...bundleReaders, ...fredReaders] },
    );

    // Invocation access: the API stack adds a non-authoritative
    // ServiceIamMember (roles/run.invoker) for its runtime service account. Do
    // not add a ServiceIamPolicy/ServiceIamBinding here; it would remove that grant.

    return { service, imageRef, account };
}

module.exports = { createService };

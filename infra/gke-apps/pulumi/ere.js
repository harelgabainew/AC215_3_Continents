"use strict";

// Phase 4: ERE in the cluster. It copies the live Cloud Run service's image,
// environment and bundle mount: the same pipeline-run folder of the bundle
// bucket, mounted read-only with the Cloud Storage FUSE CSI driver at the same
// path, so ERE_ARTIFACT_DIR keeps its live value. Nothing is copied or written
// to the bucket.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const { liveTemplate, containerEnv, escapeValue } = require("./live");
const { workloadIdentity } = require("./identity");
const { createWorkload } = require("./workload");

const ERE_PORT = 8003;
const BUNDLE_VOLUME = "ere-bundle";

// The live service's one read-only GCS mount: bucket, mount options and path.
function bundleOf(t) {
    const container = t.containers[0];
    const mounts = (container.volumeMounts || [])
        .map((mount) => ({ mount, volume: (t.volumes || []).find((v) => v.name === mount.name) }))
        .filter(({ volume }) => volume && (volume.gcs || [])[0]);
    if (mounts.length !== 1) {
        throw new pulumi.RunError(`Cloud Run ERE has ${mounts.length} GCS mounts; the GKE copy needs exactly one bundle mount.`);
    }
    const [{ mount, volume }] = mounts;
    const gcs = volume.gcs[0];
    if (!gcs.bucket) throw new pulumi.RunError("Cloud Run ERE's bundle mount names no bucket.");
    return { bucket: gcs.bucket, mountOptions: (gcs.mountOptions || []).join(","), mountPath: mount.mountPath };
}

function createEre({ project, region, namespace, provider, name, settings, dependsOn = [] }) {
    const template = liveTemplate({ project, region, name });
    const container = template.apply((t) => t.containers[0]);
    const bundle = template.apply(bundleOf);

    const account = workloadIdentity({
        project, namespace, provider, name: "ere", accountId: "antagonist-gke-ere", displayName: "ERE statistical context (GKE copy)",
    });
    // Read access to the bundle bucket, as the Cloud Run ERE account has: an
    // added member. The FUSE sidecar reads with the pod's identity.
    const grants = [
        new gcp.storage.BucketIAMMember("ere-bundle-reader", {
            bucket: bundle.bucket,
            role: "roles/storage.objectViewer",
            member: account.member,
        }),
    ];

    const env = containerEnv({ project, container, secretName: "ere-env", overrides: {} });
    const workload = createWorkload({
        namespace, provider, name: "ere",
        image: container.image,
        command: container.commands.apply((c) => (c && c.length ? c.map(escapeValue) : undefined)),
        args: container.args.apply((a) => (a && a.length ? a.map(escapeValue) : undefined)),
        env: env.env,
        stringData: env.stringData,
        secretVersions: env.secretVersions,
        account,
        // Injects the Cloud Storage FUSE sidecar.
        podAnnotations: { "gke-gcsfuse/volumes": "true" },
        volumes: [{
            name: BUNDLE_VOLUME,
            csi: {
                driver: "gcsfuse.csi.storage.gke.io",
                readOnly: true,
                volumeAttributes: bundle.apply((b) => ({
                    bucketName: b.bucket,
                    ...(b.mountOptions ? { mountOptions: b.mountOptions } : {}),
                })),
            },
        }],
        volumeMounts: [{ name: BUNDLE_VOLUME, mountPath: bundle.mountPath, readOnly: true }],
        dependsOn: [...grants, ...dependsOn],
        settings: {
            port: ERE_PORT,
            // As on Cloud Run: startup on /api/v3/ready (the FRED key is set),
            // liveness on /api/v1/health. /api/v1/ready reports the loaded bundle.
            healthPath: "/api/v1/health",
            readyPath: "/api/v3/ready",
            startup: { periodSeconds: 5, failureThreshold: 24 },
            cpu: settings.cpu,
            memory: settings.memory,
            // Cloud Run allows up to two instances.
            minReplicas: 1,
            maxReplicas: 2,
            scaleDownSeconds: 300,
            gracePeriodSeconds: 60,
        },
    });
    return { ...workload, url: `http://ere:${ERE_PORT}`, bundle, grants };
}

module.exports = { createEre, bundleOf, ERE_PORT };

"use strict";

// Vertex AI pipeline resources: a private bundle bucket, the `ere-pipeline`
// image of ml/Dockerfile, a least-privilege pipeline service account, read
// access to the FRED key, the image-substituted pipeline spec and a paused
// Cloud Scheduler job that submits a PipelineJob on demand. A run only writes
// a candidate bundle; promotion is the separate `bundleRun` setting.

const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const yaml = require("js-yaml");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const dockerBuild = require("@pulumi/docker-build");

const IMAGE_PLACEHOLDER = "__ERE_PIPELINE_IMAGE__";
// Cloud Scheduler: 1 MB maximum job payload, including about 1 KB of overhead.
const MAX_BODY_BYTES = 1000 * 1000 - 8 * 1024;

// A second document would be a KFP platform spec, which Vertex AI does not use.
function parseSpec(text, source) {
    let documents;
    try {
        documents = yaml.loadAll(text).filter((doc) => doc !== null && doc !== undefined);
    } catch (error) {
        throw new pulumi.RunError(`Pipeline spec ${source} is not valid YAML: ${error.message}`);
    }
    if (documents.length !== 1 || typeof documents[0] !== "object" || Array.isArray(documents[0])) {
        throw new pulumi.RunError(
            `Pipeline spec ${source} must contain exactly one YAML mapping; found ${documents.length} document(s).`,
        );
    }
    return documents[0];
}

// Read and checked before any cloud change; preview fails if it is unusable.
function readSpec(specPath) {
    if (!fs.existsSync(specPath) || !fs.statSync(specPath).isFile()) {
        throw new pulumi.RunError(
            `Compiled pipeline spec not found: ${specPath}. Compile it first ` +
                "(see services/ere/vertexpipeline/README.md).",
        );
    }
    const text = fs.readFileSync(specPath, "utf8");
    if (!text.includes(IMAGE_PLACEHOLDER)) {
        throw new pulumi.RunError(
            `Pipeline spec ${specPath} contains no ${IMAGE_PLACEHOLDER} placeholder; ` +
                "recompile it so the deployed image can be substituted.",
        );
    }
    parseSpec(text, specPath);
    return text;
}

function createPipeline({ project, region, repoRoot, apis, registry, settings }) {
    const specPath = path.join(repoRoot, "services", "ere", "vertexpipeline", "ere_pipeline.yaml");
    const specTemplate = readSpec(specPath);

    // ---- Bundle bucket -------------------------------------------------------
    // Holds submitted specs (pipelines/), the Vertex pipeline root
    // (pipeline-root/) and run outputs (ere/runs/<job>/{history,selection}/).
    // Private, versioned and never force-deleted: run bundles are review evidence.
    const bucket = new gcp.storage.Bucket(
        "bundles",
        {
            project,
            name: settings.bucketName,
            location: region,
            uniformBucketLevelAccess: true,
            publicAccessPrevention: "enforced",
            versioning: { enabled: true },
            forceDestroy: false,
        },
        { dependsOn: apis },
    );
    const bucketUri = pulumi.interpolate`gs://${bucket.name}`;
    const bundleRoot = pulumi.interpolate`${bucketUri}/ere/runs`;
    const pipelineRoot = pulumi.interpolate`${bucketUri}/pipeline-root`;

    // ---- Image -----------------------------------------------------------------
    // The `ere` image plus the step package (ml/Dockerfile target ere-pipeline).
    const imageName = pulumi.interpolate`${registry.prefix}/ere-pipeline`;
    const image = new dockerBuild.Image("ere-pipeline-image", {
        context: { location: repoRoot },
        dockerfile: { location: path.join(repoRoot, "ml", "Dockerfile") },
        target: "ere-pipeline",
        platforms: [dockerBuild.Platform.Linux_amd64],
        push: true,
        tags: [pulumi.interpolate`${imageName}:latest`],
        registries: registry.credentials,
    });
    // Pin by digest so every pipeline run uses exactly the reviewed image.
    const imageRef = pulumi.interpolate`${imageName}@${image.digest}`;

    // ---- Pipeline identity -----------------------------------------------------
    // Runs every pipeline step and is also the identity Cloud Scheduler uses to
    // call the Vertex AI API. It receives no project-wide storage or secret roles.
    const account = new gcp.serviceaccount.Account("ere-pipeline", {
        project,
        accountId: "ere-pipeline",
        displayName: "The Antagonist ERE (Vertex AI pipeline runner)",
    });
    const member = pulumi.interpolate`serviceAccount:${account.email}`;

    const grants = [
        // Create PipelineJobs and the custom jobs/metadata they produce.
        new gcp.projects.IAMMember("pipeline-aiplatform-user", {
            project,
            role: "roles/aiplatform.user",
            member,
        }),
        // Write step logs to Cloud Logging.
        new gcp.projects.IAMMember("pipeline-log-writer", {
            project,
            role: "roles/logging.logWriter",
            member,
        }),
        // Read/write pipeline root, specs and bundles in this bucket only.
        new gcp.storage.BucketIAMMember("pipeline-bucket-object-admin", {
            bucket: bucket.name,
            role: "roles/storage.objectAdmin",
            member,
        }),
        // Pull images from this stack's repository only.
        new gcp.artifactregistry.RepositoryIamMember("pipeline-image-reader", {
            project,
            location: region,
            repository: registry.repository.name,
            role: "roles/artifactregistry.reader",
            member,
        }),
        // Submitting a PipelineJob that runs as this account requires actAs on
        // it; the Scheduler call is authenticated as the account itself.
        new gcp.serviceaccount.IAMMember("pipeline-act-as-self", {
            serviceAccountId: account.name,
            role: "roles/iam.serviceAccountUser",
            member,
        }),
    ];

    // ---- FRED key --------------------------------------------------------------
    // Non-authoritative SecretIamMember: never removes the API runtime's access.
    let fredSecret;
    if (settings.fredApiKey) {
        const secret = new gcp.secretmanager.Secret(
            "fred-api-key",
            { project, secretId: "ere-pipeline-fred-api-key", replication: { auto: {} } },
            { dependsOn: apis },
        );
        const version = new gcp.secretmanager.SecretVersion("fred-api-key-version", {
            secret: secret.id,
            secretData: settings.fredApiKey,
        });
        fredSecret = { secretId: secret.secretId, dependsOn: [version] };
    } else {
        fredSecret = { secretId: pulumi.output(settings.fredSecretId), dependsOn: apis };
    }
    grants.push(
        new gcp.secretmanager.SecretIamMember(
            "pipeline-fred-key-access",
            {
                project,
                secretId: fredSecret.secretId,
                role: "roles/secretmanager.secretAccessor",
                member,
            },
            { dependsOn: fredSecret.dependsOn },
        ),
    );
    const fredSecretVersion = pulumi.interpolate`projects/${project}/secrets/${fredSecret.secretId}/versions/latest`;

    // ---- Pipeline spec with the pushed image -----------------------------------
    const spec = imageRef.apply((ref) => {
        const text = specTemplate.split(IMAGE_PLACEHOLDER).join(ref);
        const sha256 = crypto.createHash("sha256").update(text, "utf8").digest("hex");
        return { text, sha256, pipelineSpec: parseSpec(text, specPath) };
    });

    // Content-addressed copy of exactly what the scheduler submits, kept for
    // review and for manual submission with the Vertex AI SDK.
    const specObject = new gcp.storage.BucketObject("pipeline-spec", {
        bucket: bucket.name,
        name: spec.apply((s) => `pipelines/ere_pipeline-${s.sha256.slice(0, 12)}.yaml`),
        content: spec.apply((s) => s.text),
        contentType: "application/yaml",
    });
    const specUri = pulumi.interpolate`${bucketUri}/${specObject.name}`;

    // ---- Cloud Scheduler trigger -----------------------------------------------
    // v1 PipelineJob create request. The spec is sent inline as `pipelineSpec`:
    // the REST `templateUri` field accepts only Vertex Template Registry URIs,
    // not gs:// paths. Vertex generates the job name; the pipeline writes its
    // bundle to <bundle_root>/<job name>/.
    const requestBody = pulumi
        .all([spec, account.email, pipelineRoot, bundleRoot, fredSecretVersion])
        .apply(([s, serviceAccount, gcsOutputDirectory, bundleRootValue, fredSecretValue]) => {
            const json = JSON.stringify({
                displayName: "ere-bundle",
                pipelineSpec: s.pipelineSpec,
                serviceAccount,
                runtimeConfig: {
                    gcsOutputDirectory,
                    parameterValues: {
                        bundle_root: bundleRootValue,
                        fred_secret: fredSecretValue,
                        vintage: settings.vintage,
                    },
                },
            });
            const bytes = Buffer.byteLength(json, "utf8");
            if (bytes > MAX_BODY_BYTES) {
                throw new pulumi.RunError(
                    `PipelineJob request is ${bytes} bytes; Cloud Scheduler allows about ${MAX_BODY_BYTES}.`,
                );
            }
            return Buffer.from(json, "utf8").toString("base64");
        });

    const schedulerJob = new gcp.cloudscheduler.Job(
        "ere-pipeline-run",
        {
            project,
            region,
            name: "ere-pipeline-run",
            description: "Submits the ERE Vertex AI pipeline (candidate bundle only; never promotes it).",
            schedule: settings.schedule,
            timeZone: settings.timeZone,
            paused: settings.paused,
            // A retried POST would start a duplicate pipeline run.
            retryConfig: { retryCount: 0 },
            httpTarget: {
                httpMethod: "POST",
                uri: `https://${region}-aiplatform.googleapis.com/v1/projects/${project}/locations/${region}/pipelineJobs`,
                headers: { "Content-Type": "application/json" },
                body: requestBody,
                oauthToken: {
                    serviceAccountEmail: account.email,
                    scope: "https://www.googleapis.com/auth/cloud-platform",
                },
            },
        },
        { dependsOn: [...apis, ...grants, specObject] },
    );

    return {
        bucket,
        bundleRoot,
        pipelineRoot,
        specUri,
        imageRef,
        account,
        fredSecretVersion,
        fredSecret,
        schedulerJob,
    };
}

module.exports = { createPipeline };

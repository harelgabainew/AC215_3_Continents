"use strict";

// Vertex AI pipeline resources, mirroring services/ere/pulumi/pipeline.js: a
// private runs bucket, the CPU and CUDA training images, a least-privilege
// pipeline service account, the W&B key in Secret Manager, the image-substituted
// pipeline spec, a Cloud Scheduler job that submits a PipelineJob on its monthly
// schedule (or on demand while paused), and the releases bucket. A full run whose six runs all improve MRR@5
// publishes its best run there and starts a RAG revision that loads it.

const crypto = require("crypto");
const fs = require("fs");
const path = require("path");
const yaml = require("js-yaml");
const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");
const dockerBuild = require("@pulumi/docker-build");

const CPU_PLACEHOLDER = "__RERANKER_CPU_IMAGE__";
const GPU_PLACEHOLDER = "__RERANKER_GPU_IMAGE__";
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
            `Compiled pipeline spec not found: ${specPath}. Compile it first (see the README).`,
        );
    }
    const text = fs.readFileSync(specPath, "utf8");
    for (const placeholder of [CPU_PLACEHOLDER, GPU_PLACEHOLDER]) {
        if (!text.includes(placeholder)) {
            throw new pulumi.RunError(
                `Pipeline spec ${specPath} contains no ${placeholder} placeholder; ` +
                    "recompile it so the deployed images can be substituted.",
            );
        }
    }
    parseSpec(text, specPath);
    return text;
}

// One Dockerfile, two torch builds from the same lock (build arg TORCH).
function trainingImage(name, torch, { repoRoot, registry }) {
    const imageName = pulumi.interpolate`${registry.prefix}/${name}`;
    const image = new dockerBuild.Image(`${name}-image`, {
        context: { location: repoRoot },
        dockerfile: {
            location: path.join(repoRoot, "experiments", "pam", "reranker-vertex-ai", "Dockerfile"),
        },
        target: "runtime",
        buildArgs: { TORCH: torch },
        platforms: [dockerBuild.Platform.Linux_amd64],
        push: true,
        tags: [pulumi.interpolate`${imageName}:latest`],
        registries: registry.credentials,
    });
    // Pin by digest so every pipeline run uses exactly the reviewed image.
    return pulumi.interpolate`${imageName}@${image.digest}`;
}

// Artifact Registry repository of a Docker image reference, e.g.
// us-central1-docker.pkg.dev/<project>/<repository>/<image>@sha256:...
function imageRepository(ref) {
    const match = /^([a-z0-9-]+)-docker\.pkg\.dev\/([^/]+)\/([^/]+)\/./.exec(ref);
    if (!match) {
        throw new Error(`RAG image ${ref} is not an Artifact Registry Docker image`);
    }
    return { location: match[1], project: match[2], repository: match[3] };
}

function createPipeline({ project, region, repoRoot, apis, registry, settings, ragService }) {
    const specPath = path.join(
        repoRoot, "experiments", "pam", "reranker-vertex-ai", "vertexpipeline", "reranker_pipeline.yaml",
    );
    const specTemplate = readSpec(specPath);

    // ---- Runs bucket ---------------------------------------------------------
    // Holds submitted specs (pipelines/), the Vertex pipeline root
    // (pipeline-root/) and run outputs (runs/<job>/<run>/, runs/<job>/comparison/).
    // Private, versioned and never force-deleted: runs are review evidence.
    const bucket = new gcp.storage.Bucket(
        "runs",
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
    const runsRoot = pulumi.interpolate`${bucketUri}/runs`;
    const pipelineRoot = pulumi.interpolate`${bucketUri}/pipeline-root`;

    // ---- Images --------------------------------------------------------------
    const cpuImageRef = trainingImage("reranker-cpu", "cpu", { repoRoot, registry });
    const gpuImageRef = trainingImage("reranker-gpu", "cu129", { repoRoot, registry });

    // ---- Pipeline identity -----------------------------------------------------
    // Runs every pipeline step and is also the identity Cloud Scheduler uses to
    // call the Vertex AI API. It receives no project-wide storage or secret roles.
    const account = new gcp.serviceaccount.Account("reranker-training", {
        project,
        accountId: "reranker-training",
        displayName: "Reranker training (Vertex AI pipeline runner)",
    });
    const member = pulumi.interpolate`serviceAccount:${account.email}`;
    const ragImageRepository = ragService && {
        project: ragService.image.apply((ref) => imageRepository(ref).project),
        location: ragService.image.apply((ref) => imageRepository(ref).location),
        repository: ragService.image.apply((ref) => imageRepository(ref).repository),
    };

    // ---- W&B key ---------------------------------------------------------------
    const wandbSecret = new gcp.secretmanager.Secret(
        "wandb-api-key",
        { project, secretId: "reranker-vertex-ai-wandb-api-key", replication: { auto: {} } },
        { dependsOn: apis },
    );
    const wandbSecretValue = new gcp.secretmanager.SecretVersion("wandb-api-key-version", {
        secret: wandbSecret.id,
        secretData: settings.wandbApiKey,
    });
    const wandbSecretVersion = pulumi.interpolate`projects/${project}/secrets/${wandbSecret.secretId}/versions/latest`;

    // ---- Releases bucket ---------------------------------------------------------
    // <model_version>/ exports (the format services/rag_api validates),
    // published/<job>.json records and current.json, which each RAG instance reads
    // once at startup (the publish step starts a new revision to load a release).
    // Separate from the runs bucket so readers never see training data. Versioned:
    // an earlier current.json can be restored to roll back.
    const releasesBucket = new gcp.storage.Bucket(
        "releases",
        {
            project,
            name: settings.releasesBucketName,
            location: region,
            uniformBucketLevelAccess: true,
            publicAccessPrevention: "enforced",
            versioning: { enabled: true },
            forceDestroy: false,
        },
        { dependsOn: apis },
    );
    const releasesRoot = pulumi.interpolate`gs://${releasesBucket.name}`;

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
        // Read/write pipeline root, specs and runs in this bucket only.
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
        // Read the W&B key at step start (metadata-server token, REST :access).
        new gcp.secretmanager.SecretIamMember(
            "pipeline-wandb-key-access",
            {
                project,
                secretId: wandbSecret.secretId,
                role: "roles/secretmanager.secretAccessor",
                member,
            },
            { dependsOn: [wandbSecretValue] },
        ),
        // The publish step writes exports, records and current.json.
        new gcp.storage.BucketIAMMember("pipeline-releases-object-admin", {
            bucket: releasesBucket.name,
            role: "roles/storage.objectAdmin",
            member,
        }),
        // The publish step rolls the RAG service onto each release: it updates
        // the service's template label (Developer, on this service only), which
        // needs actAs on the service's runtime account and read access to the
        // repository holding the service's image (Cloud Run checks that the
        // deployer can pull it), then reads /ready (Invoker) to confirm the
        // release loaded.
        ...(ragService
            ? [
                new gcp.artifactregistry.RepositoryIamMember("pipeline-rag-image-reader", {
                    project: ragImageRepository.project,
                    location: ragImageRepository.location,
                    repository: ragImageRepository.repository,
                    role: "roles/artifactregistry.reader",
                    member,
                }),
                new gcp.cloudrunv2.ServiceIamMember("pipeline-rag-developer", {
                    project: ragService.project,
                    location: ragService.region,
                    name: ragService.serviceName,
                    role: "roles/run.developer",
                    member,
                }),
                new gcp.cloudrunv2.ServiceIamMember("pipeline-rag-invoker", {
                    project: ragService.project,
                    location: ragService.region,
                    name: ragService.serviceName,
                    role: "roles/run.invoker",
                    member,
                }),
                new gcp.serviceaccount.IAMMember("pipeline-act-as-rag-runtime", {
                    serviceAccountId: pulumi.interpolate`projects/${ragService.project}/serviceAccounts/${ragService.runtimeAccount}`,
                    role: "roles/iam.serviceAccountUser",
                    member,
                }),
            ]
            : []),
    ];

    // ---- Pipeline spec with the pushed images ------------------------------------
    const spec = pulumi.all([cpuImageRef, gpuImageRef]).apply(([cpuRef, gpuRef]) => {
        const text = specTemplate.split(CPU_PLACEHOLDER).join(cpuRef).split(GPU_PLACEHOLDER).join(gpuRef);
        const sha256 = crypto.createHash("sha256").update(text, "utf8").digest("hex");
        return { text, sha256, pipelineSpec: parseSpec(text, specPath) };
    });

    // Content-addressed copy of exactly what the scheduler submits, kept for
    // review and for manual submission with the Vertex AI SDK.
    const specObject = new gcp.storage.BucketObject("pipeline-spec", {
        bucket: bucket.name,
        name: spec.apply((s) => `pipelines/reranker_pipeline-${s.sha256.slice(0, 12)}.yaml`),
        content: spec.apply((s) => s.text),
        contentType: "application/yaml",
    });
    const specUri = pulumi.interpolate`${bucketUri}/${specObject.name}`;

    // ---- Cloud Scheduler trigger -----------------------------------------------
    // v1 PipelineJob create request with the spec inline as `pipelineSpec` (the
    // REST `templateUri` field does not accept gs:// paths). Vertex generates the
    // job name; runs are written to <runs_root>/<job name>/ and grouped in W&B by it.
    const requestBody = pulumi
        .all([spec, account.email, pipelineRoot, runsRoot, wandbSecretVersion, releasesRoot,
            ragService ? ragService.resourceName : "", ragService ? ragService.url : ""])
        .apply(([s, serviceAccount, gcsOutputDirectory, runsRootValue, wandbSecretName, releasesRootValue, ragServiceName, ragUrl]) => {
            const json = JSON.stringify({
                displayName: `reranker-vertex-ai-${settings.runKind}`,
                pipelineSpec: s.pipelineSpec,
                serviceAccount,
                runtimeConfig: {
                    gcsOutputDirectory,
                    parameterValues: {
                        runs_root: runsRootValue,
                        wandb_secret: wandbSecretName,
                        run_kind: settings.runKind,
                        releases_root: releasesRootValue,
                        min_mrr_gain: settings.minMrrGain,
                        rag_service: ragServiceName,
                        rag_url: ragUrl,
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
        "reranker-pipeline-run",
        {
            project,
            region,
            name: "reranker-vertex-ai-run",
            description: `Submits the reranker Vertex AI pipeline (${settings.runKind}); a full run that passes the MRR@5 gate publishes a RAG reranker release.`,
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
        runsRoot,
        pipelineRoot,
        specUri,
        cpuImageRef,
        gpuImageRef,
        account,
        wandbSecretVersion,
        schedulerJob,
        releasesBucket,
        releasesRoot,
    };
}

module.exports = { createPipeline, imageRepository };

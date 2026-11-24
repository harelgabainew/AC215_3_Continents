"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const test = require("node:test");
const pulumi = require("@pulumi/pulumi");

const registrations = [];
pulumi.runtime.setMocks({
    newResource(args) {
        registrations.push({ type: args.type, name: args.name, inputs: args.inputs });
        const state = { ...args.inputs };
        if (args.type === "docker-build:index:Image") state.digest = "sha256:" + "d".repeat(64);
        if (args.type === "gcp:serviceaccount/account:Account") {
            state.email = `${args.inputs.accountId}@test-project.iam.gserviceaccount.com`;
            state.name = `projects/test-project/serviceAccounts/${state.email}`;
        }
        if (args.type === "gcp:secretmanager/secret:Secret") state.secretId = args.inputs.secretId;
        return { id: `${args.name}-id`, state };
    },
    call(args) { return args.inputs; },
}, "antagonist-ere", "test", false);
const { createPipeline } = require("../pipeline");

const realRoot = path.resolve(__dirname, "..", "..", "..", "..");
const registry = {
    repository: { name: pulumi.output("antagonist-ere") },
    prefix: pulumi.output("us-central1-docker.pkg.dev/test-project/antagonist-ere"),
    credentials: [{ address: "us-central1-docker.pkg.dev", username: "oauth2accesstoken", password: "x" }],
};
const baseSettings = {
    bucketName: "test-bundles", fredSecretId: "antagonist-api-fred-api-key", fredApiKey: undefined,
    vintage: "2026-11-05", schedule: "0 6 1 * *", timeZone: "Etc/UTC", paused: true,
};
const build = (overrides = {}, repoRoot = realRoot) =>
    createPipeline({ project: "test-project", region: "us-central1", repoRoot, apis: [], registry, settings: { ...baseSettings, ...overrides } });
const settle = async (result) => {
    await pulumi.all([result.bucket.name, result.account.email, result.schedulerJob.name, result.specUri, result.imageRef]).promise();
};
const since = (mark) => registrations.slice(mark);
const only = (list, type) => list.filter((r) => r.type === type);

function tempRoot(specText) {
    const root = fs.mkdtempSync(path.join(os.tmpdir(), "ere-pulumi-spec-"));
    const dir = path.join(root, "services", "ere", "vertexpipeline");
    fs.mkdirSync(dir, { recursive: true });
    if (specText !== null) fs.writeFileSync(path.join(dir, "ere_pipeline.yaml"), specText);
    return root;
}
function withSpec(specText, fn) {
    const root = tempRoot(specText);
    try { return fn(root); } finally { fs.rmSync(root, { recursive: true, force: true }); }
}

test("bundle bucket is private, versioned, uniform-access and never force-deleted", async () => {
    const mark = registrations.length;
    await settle(build());
    const bucket = only(since(mark), "gcp:storage/bucket:Bucket")[0].inputs;
    assert.equal(bucket.name, "test-bundles");
    assert.equal(bucket.location, "us-central1");
    assert.equal(bucket.uniformBucketLevelAccess, true);
    assert.equal(bucket.publicAccessPrevention, "enforced");
    assert.deepEqual(bucket.versioning, { enabled: true });
    assert.equal(bucket.forceDestroy, false);
});

test("pipeline service account holds only the least-privilege grants the code defines", async () => {
    const mark = registrations.length;
    const result = await build();
    await settle(result);
    const made = since(mark);
    const account = only(made, "gcp:serviceaccount/account:Account");
    assert.equal(account.length, 1);
    assert.equal(account[0].inputs.accountId, "ere-pipeline");
    const grants = {
        project: only(made, "gcp:projects/iAMMember:IAMMember").map((r) => r.inputs.role).sort(),
        bucket: only(made, "gcp:storage/bucketIAMMember:BucketIAMMember").map((r) => r.inputs.role),
        repo: only(made, "gcp:artifactregistry/repositoryIamMember:RepositoryIamMember").map((r) => r.inputs.role),
        sa: only(made, "gcp:serviceaccount/iAMMember:IAMMember").map((r) => r.inputs.role),
        secret: only(made, "gcp:secretmanager/secretIamMember:SecretIamMember").map((r) => r.inputs.role),
    };
    assert.deepEqual(grants.project, ["roles/aiplatform.user", "roles/logging.logWriter"]);
    assert.deepEqual(grants.bucket, ["roles/storage.objectAdmin"]);
    assert.deepEqual(grants.repo, ["roles/artifactregistry.reader"]);
    assert.deepEqual(grants.sa, ["roles/iam.serviceAccountUser"]);
    assert.deepEqual(grants.secret, ["roles/secretmanager.secretAccessor"]);
    // Storage and secret access are resource-scoped, never project-wide, and nothing is public.
    assert.ok(!grants.project.some((role) => /storage|secretmanager|owner|editor/i.test(role)));
    const members = made.filter((r) => /IAMMember|IamMember/.test(r.type)).map((r) => r.inputs.member);
    const expected = "serviceAccount:ere-pipeline@test-project.iam.gserviceaccount.com";
    assert.ok(members.length === 6 && members.every((member) => member === expected), members.join(","));
    assert.equal(only(made, "gcp:storage/bucketIAMMember:BucketIAMMember")[0].inputs.bucket, "test-bundles");
    assert.equal(only(made, "gcp:secretmanager/secretIamMember:SecretIamMember")[0].inputs.secretId, "antagonist-api-fred-api-key");
});

test("scheduler job is paused by default, never retries, and submits a candidate PipelineJob as the pipeline account", async () => {
    const mark = registrations.length;
    const result = await build();
    await settle(result);
    const job = only(since(mark), "gcp:cloudscheduler/job:Job")[0].inputs;
    assert.equal(job.paused, true);
    assert.equal(job.name, "ere-pipeline-run");
    assert.equal(job.schedule, "0 6 1 * *");
    assert.equal(job.timeZone, "Etc/UTC");
    assert.deepEqual(job.retryConfig, { retryCount: 0 });
    assert.equal(job.httpTarget.httpMethod, "POST");
    assert.equal(job.httpTarget.uri, "https://us-central1-aiplatform.googleapis.com/v1/projects/test-project/locations/us-central1/pipelineJobs");
    assert.equal(job.httpTarget.oauthToken.serviceAccountEmail, "ere-pipeline@test-project.iam.gserviceaccount.com");
    const body = JSON.parse(Buffer.from(job.httpTarget.body, "base64").toString("utf8"));
    assert.equal(body.serviceAccount, "ere-pipeline@test-project.iam.gserviceaccount.com");
    assert.equal(body.runtimeConfig.gcsOutputDirectory, "gs://test-bundles/pipeline-root");
    assert.equal(body.runtimeConfig.parameterValues.bundle_root, "gs://test-bundles/ere/runs");
    assert.equal(body.runtimeConfig.parameterValues.vintage, "2026-11-05");
    assert.equal(body.runtimeConfig.parameterValues.fred_secret, "projects/test-project/secrets/antagonist-api-fred-api-key/versions/latest");
    const text = JSON.stringify(body.pipelineSpec);
    assert.ok(!text.includes("__ERE_PIPELINE_IMAGE__"), "placeholder must be substituted");
    assert.ok(text.includes("@sha256:" + "d".repeat(64)), "image must be pinned by digest");
});

test("scheduler is unpaused only when settings.paused is false", async () => {
    const mark = registrations.length;
    await settle(await build({ paused: false }));
    assert.equal(only(since(mark), "gcp:cloudscheduler/job:Job")[0].inputs.paused, false);
});

test("pipeline spec is uploaded content-addressed and image is pinned by digest", async () => {
    const mark = registrations.length;
    const result = await build();
    const [specUri, imageRef] = await pulumi.all([result.specUri, result.imageRef]).promise();
    assert.match(specUri, /^gs:\/\/test-bundles\/pipelines\/ere_pipeline-[0-9a-f]{12}\.yaml$/);
    assert.match(imageRef, /\/ere-pipeline@sha256:d{64}$/);
    const image = only(since(mark), "docker-build:index:Image")[0].inputs;
    assert.equal(image.target, "ere-pipeline");
    assert.equal(image.push, true);
    const object = only(since(mark), "gcp:storage/bucketObject:BucketObject")[0].inputs;
    assert.equal(object.contentType, "application/yaml");
    assert.ok(object.content.value.includes("@sha256:" + "d".repeat(64)));
    assert.ok(!object.content.value.includes("__ERE_PIPELINE_IMAGE__"));
});

test("fredApiKey setting creates a stack-owned secret instead of reusing the API's", async () => {
    const mark = registrations.length;
    await settle(await build({ fredApiKey: pulumi.secret("not-a-real-key") }));
    const made = since(mark);
    assert.equal(only(made, "gcp:secretmanager/secret:Secret")[0].inputs.secretId, "ere-pipeline-fred-api-key");
    assert.equal(only(made, "gcp:secretmanager/secretVersion:SecretVersion").length, 1);
    assert.equal(only(made, "gcp:secretmanager/secretIamMember:SecretIamMember")[0].inputs.secretId, "ere-pipeline-fred-api-key");
    const noKey = since(registrations.length);
    assert.equal(only(noKey, "gcp:secretmanager/secret:Secret").length, 0);
});

test("unusable pipeline specs are rejected before any resource is created", () => {
    const mark = registrations.length;
    withSpec(null, (root) => assert.throws(() => build({}, root), /Compiled pipeline spec not found/));
    withSpec("a: 1\n", (root) => assert.throws(() => build({}, root), /contains no __ERE_PIPELINE_IMAGE__ placeholder/));
    withSpec("image: __ERE_PIPELINE_IMAGE__\n---\nother: 2\n", (root) => assert.throws(() => build({}, root), /exactly one YAML mapping; found 2/));
    withSpec("- __ERE_PIPELINE_IMAGE__\n", (root) => assert.throws(() => build({}, root), /exactly one YAML mapping/));
    withSpec("image: __ERE_PIPELINE_IMAGE__\n  bad: [unclosed\n", (root) => assert.throws(() => build({}, root), /not valid YAML/));
    assert.equal(registrations.length, mark, "validation must fail before registering resources");
});

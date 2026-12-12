"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const pulumi = require("@pulumi/pulumi");
const { readDiscussionSettings, imageDigest } = require("../discussion-config");
const registrations = [];
pulumi.runtime.setMocks({
    newResource(args) {
        registrations.push(args);
        return { id: `${args.name}-id`, state: { ...args.inputs,
            email: `${args.name}@test-project.iam.gserviceaccount.com`,
            uri: "https://test-worker.run.app",
        } };
    },
    call(args) { return args.token.includes("getProject") ? { ...args.inputs, number: "123456789" } : args.inputs; },
}, "test-project", "staging", false);
const { createDiscussion } = require("../discussion");
const config = (values = {}) => ({ get: (key) => values[key], getBoolean: (key) => values[key], getNumber: (key) => values[key], getObject: (key) => values[key] });
const context = { authStackName: "org/auth/staging", serviceName: "test-api" };

test("existing stacks remain unchanged unless resources are explicitly enabled", () => {
    const settings = readDiscussionSettings(config(), context);
    const before = registrations.length;
    assert.deepEqual(createDiscussion({ settings }), { apiEnvs: [], dependencies: [] });
    assert.equal(registrations.length, before);
    assert.throws(() => readDiscussionSettings(config({ discussionEnabled: true }), context), /require discussionInfrastructure/);
});

test("preparation requires full dispatch, hosted generation and adequate worker timeout", () => {
    assert.throws(() => readDiscussionSettings(config({claimPreparationEnabled:true}),context), /require discussionInfrastructure/);
    const base = {discussionInfrastructure:true, discussionEnabled:true, discussionPreparationEnabled:true, claimPreparationEnabled:true};
    assert.throws(() => readDiscussionSettings(config(base),context), /dispatch/);
    const active = {...base, discussionDispatchEnabled:true, discussionReconcilerPaused:false};
    assert.throws(() => readDiscussionSettings(config(active),context), /provider/);
    const ready = {...active, discussionGenerationProvider:'vertex',discussionGenerationModel:'reviewed-model'};
    assert.throws(() => readDiscussionSettings(config({...ready,discussionStageSeconds:100}),context), /discussionStageSeconds/);
    const settings = readDiscussionSettings(config(ready),context);
    assert.equal(settings.preparation, true);
    assert.equal(settings.claimPreparation, true);
    assert.equal(settings.preparationGenerationCalls, 8);
});

test("a standby copy may pause its reconciler with preparation on, but still needs dispatch", () => {
    const ready = {discussionInfrastructure:true, discussionEnabled:true, discussionPreparationEnabled:true, claimPreparationEnabled:true,
        discussionDispatchEnabled:true, discussionGenerationProvider:'vertex', discussionGenerationModel:'reviewed-model'};
    assert.throws(() => readDiscussionSettings(config({...ready, discussionReconcilerPaused:true}),context), /unpaused reconciler/);
    const standby = readDiscussionSettings(config({...ready, discussionReconcilerPaused:true, discussionStandby:true}),context);
    assert.equal(standby.reconcilerPaused, true);
    assert.equal(standby.preparation, true);
    assert.throws(() => readDiscussionSettings(config({...ready, discussionDispatchEnabled:false, discussionReconcilerPaused:true, discussionStandby:true}),context), /dispatch/);
});

test("Phase 5 remains opt-in and requires the existing hosted execution prerequisites", () => {
    assert.throws(() => readDiscussionSettings(config({phase5ReportsEnabled:true}),context), /require discussionInfrastructure/);
    assert.throws(() => readDiscussionSettings(config({discussionInfrastructure:true, phase5ReportsEnabled:true}),context), /synthesis/);
    assert.throws(() => readDiscussionSettings(config({discussionInfrastructure:true, claimAssessmentEnabled:true}),context), /claimPreparationEnabled/);
    const settings = readDiscussionSettings(config({discussionInfrastructure:true, discussionEnabled:true,
        discussionSynthesisEnabled:true, phase5ReportsEnabled:true, claimPreparationEnabled:true,
        claimAssessmentEnabled:true, discussionDispatchEnabled:true, discussionReconcilerPaused:false,
        discussionGenerationProvider:'vertex', discussionGenerationModel:'reviewed-model'}),context);
    assert.equal(settings.caseReports,true);
    assert.equal(settings.claimAssessment,true);
});

test("hosted configuration rejects insecure identity, mutable promotions and invalid limits", () => {
    assert.throws(() => readDiscussionSettings(config({ discussionInfrastructure: true }), { serviceName: "api" }), /requires authStack/);
    for (const value of ["image:latest", "image@sha256:abc", "https://image@sha256:" + "a".repeat(64)]) assert.throws(() => imageDigest(value));
    assert.equal(imageDigest("us-central1-docker.pkg.dev/project/repo/api@sha256:" + "a".repeat(64)).slice(-64), "a".repeat(64));
    assert.throws(() => readDiscussionSettings(config({ discussionInfrastructure: true, discussionMaxInstances: 0 }), context), /discussionMaxInstances/);
    assert.throws(() => readDiscussionSettings(config({ discussionInfrastructure: true, discussionStageSeconds: 901 }), context), /discussionStageSeconds/);
    assert.throws(() => readDiscussionSettings(config({ discussionInfrastructure: true, discussionLeaseSeconds: 301 }), context), /discussionLeaseSeconds/);
    assert.throws(() => readDiscussionSettings(config({ discussionInfrastructure: true, discussionDatabase: "(default)" }), context), /named database/);
    assert.throws(() => readDiscussionSettings(config({ discussionInfrastructure: true, discussionGenerationProvider: "ollama" }), context), /local only/);
    assert.throws(() => readDiscussionSettings(config({ discussionInfrastructure: true, discussionAlertsEnabled: true }), context), /notification channel/);
    assert.throws(() => readDiscussionSettings(config({ discussionInfrastructure: true, discussionNotificationChannels: ["person@example.com"] }), context), /channel resource names/);
    assert.throws(() => readDiscussionSettings(config({ discussionInfrastructure: true, discussionSynthesisEnabled: true, discussionGenerationProvider: "openai_compatible", discussionGenerationModel: "reviewed", discussionGenerationBaseUrl: "http://localhost" }), context), /HTTPS/);
});

test("resource graph keeps worker private, persistence protected and identities scoped", async () => {
    const settings = readDiscussionSettings(config({ discussionInfrastructure: true, discussionGenerationProvider: "vertex", discussionGenerationModel: "explicit-reviewed-model" }), context);
    const result = createDiscussion({ project: "test-project", region: "us-central1", settings,
        image: "registry/api@sha256:" + "a".repeat(64), apiAccount: { email: pulumi.output("api@test-project.iam.gserviceaccount.com") }, apis: [],
        providerSecrets: { jev: { secretId: "jev-key", env: { name: "JEV_API_KEY", valueSource: { secretKeyRef: { secret: "jev-key", version: "1" } } } } },
        downstream: [{ name: "rag", project: "test-project", region: "us-central1", serviceName: "rag", envs: [{ name: "RAG_API_URL", value: "https://rag.run.app" }] }],
        logLevel: "INFO",
    });
    await pulumi.all([result.worker.urn, result.scheduler.urn, result.dashboard.urn, ...result.dependencies.map((resource) => resource.urn)]).promise();
    const byName = (name) => registrations.find((item) => item.name === name);
    const worker = byName("discussion-worker").inputs;
    assert.equal(worker.template.maxInstanceRequestConcurrency, 1);
    assert.equal(worker.template.scaling.maxInstanceCount, 2);
    assert.equal(worker.template.timeout, "960s");
    assert.equal(worker.template.containers[0].startupProbe.httpGet.path, "/health");
    assert.equal(worker.template.containers[0].image, "registry/api@sha256:" + "a".repeat(64));
    assert.equal(byName("discussion-database").inputs.deleteProtectionState, "DELETE_PROTECTION_ENABLED");
    assert.equal(byName("discussion-expiry").inputs.field, "expires_at");
    assert.equal(byName("discussion-reconcile").inputs.paused, true);
    assert.equal(byName("discussion-queue").inputs.retryConfig.maxAttempts, 2);
    assert.equal(byName("discussion-vertex-user").inputs.role, "roles/aiplatform.user");
    assert.ok(registrations.filter((item) => item.type.includes("IamMember")).every((item) => !["allUsers", "allAuthenticatedUsers"].includes(item.inputs.member)));
    assert.match(byName("discussion-api-store").inputs.condition.expression, /databases\/test-api-discussion-jobs/);
    const apiNames = result.apiEnvs.map((env) => env.name);
    assert.ok(!apiNames.includes("DISCUSSION_GENERATION_API_KEY"));
    assert.ok(!apiNames.includes("DISCUSSION_DEVELOPMENT_UID"));
    const workerEnvs = worker.template.containers[0].envs;
    const resolvedApiEnvs = await pulumi.output(result.apiEnvs).promise();
    for (const env of workerEnvs.filter((env) => env.name.startsWith("DISCUSSION_GENERATION_") || env.name.startsWith("DISCUSSION_VERTEX_"))) {
        assert.deepEqual(resolvedApiEnvs.find((candidate) => candidate.name === env.name), env, "API and worker must fingerprint the same public generation configuration");
    }
    assert.equal(workerEnvs.find((env) => env.name === "DISCUSSION_DISPATCH_ENABLED").value, "false");
    assert.equal(workerEnvs.find((env) => env.name === "DISCUSSION_SYNTHESIS_ENABLED").value, "false");
    assert.equal(workerEnvs.find((env) => env.name === "DISCUSSION_GENERATION_TIMEOUT").value, "240");
    assert.equal(workerEnvs.find((env) => env.name === "DISCUSSION_GENERATION_MAX_OUTPUT_TOKENS").value, "4096");
    assert.equal(workerEnvs.find((env) => env.name === "DISCUSSION_GENERATION_CONTEXT_TOKENS").value, "131072");
    assert.deepEqual(result.alerts, []);
});

test("operational alerts reuse explicit channels and remain disabled until enabled", async () => {
    const channel = "projects/test-project/notificationChannels/123";
    const settings = readDiscussionSettings(config({ discussionInfrastructure: true, discussionNotificationChannels: [channel] }), context);
    const result = createDiscussion({ project: "test-project", region: "us-central1", settings,
        image: "registry/api@sha256:" + "b".repeat(64), apiAccount: { email: pulumi.output("api@test-project.iam.gserviceaccount.com") }, apis: [], providerSecrets: {}, downstream: [], logLevel: "INFO" });
    await pulumi.all(result.alerts.map((resource) => resource.urn)).promise();
    const alerts = registrations.filter((item) => item.type === "gcp:monitoring/alertPolicy:AlertPolicy");
    assert.equal(alerts.length, 2);
    assert.ok(alerts.every((item) => item.inputs.enabled === false));
    assert.ok(alerts.every((item) => JSON.stringify(item.inputs.notificationChannels) === JSON.stringify([channel])));
    const delay = alerts.find((item) => item.name === "discussion-dispatch-delay").inputs.conditions[0].conditionThreshold;
    assert.equal(delay.thresholdValue, 300000);
    assert.equal(delay.duration, "600s");
    assert.equal(delay.evaluationMissingData, "EVALUATION_MISSING_DATA_INACTIVE");
    assert.match(delay.filter, /queue\/task_attempt_delays/);
    const errors = alerts.find((item) => item.name === "discussion-worker-errors").inputs.conditions[0].conditionThreshold;
    assert.equal(errors.thresholdValue, 2);
    assert.match(errors.filter, /response_code_class="5xx"/);
    assert.ok(!registrations.some((item) => item.type.includes("notificationChannel")));
});

test("preparation flags and budgets match API and private worker", async () => {
    const settings = readDiscussionSettings(config({discussionInfrastructure:true, discussionEnabled:true,
        discussionSynthesisEnabled:true, phase5ReportsEnabled:true, claimAssessmentEnabled:true,
        discussionPreparationEnabled:true, claimPreparationEnabled:true, discussionDispatchEnabled:true,
        discussionReconcilerPaused:false, discussionGenerationProvider:'vertex',discussionGenerationModel:'reviewed'}),context);
    const start = registrations.length;
    const result = createDiscussion({project:'test-project', region:'us-central1',settings,image:'registry/api@sha256:'+'c'.repeat(64),
        apiAccount:{email:pulumi.output('api@test-project.iam.gserviceaccount.com')},apis:[],providerSecrets:{},downstream:[],logLevel:'INFO'});
    await pulumi.all([result.worker.urn,result.scheduler.urn]).promise();
    const worker = registrations.slice(start).find(r=>r.name==='discussion-worker').inputs;
    const api = await pulumi.output(result.apiEnvs).promise();
    for (const [name,value] of [['PHASE5_REPORTS_ENABLED','true'],['CLAIM_ASSESSMENT_ENABLED','true'],['CLAIM_PREPARATION_ENABLED','true'],['DISCUSSION_PREPARATION_ENABLED','true'],['DISCUSSION_PREPARATION_GENERATION_CALLS','8']]) {
        assert.equal(api.find(e=>e.name===name).value,value);
        assert.equal(worker.template.containers[0].envs.find(e=>e.name===name).value,value);
    }
    assert.equal(registrations.slice(start).find(r=>r.name==='discussion-reconcile').inputs.paused,false);
});

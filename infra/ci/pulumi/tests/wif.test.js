"use strict";

const assert = require("node:assert/strict");
const path = require("node:path");
const test = require("node:test");
const { spawnSync } = require("node:child_process");

const harness = path.join(__dirname, "run-program.js");
const repo = "example-org/example-repo";
const baseConfig = {
    "gcp:project": "test-project",
    "antagonist-ci:githubRepository": repo,
};

// Runs the Pulumi program in a fresh process so each case gets its own config
// and module-load failures (Pulumi throws at require time) are observable.
function run(overrides = {}) {
    const config = { ...baseConfig, ...overrides };
    for (const key of Object.keys(config)) if (config[key] === undefined) delete config[key];
    const result = spawnSync(process.execPath, [harness], {
        cwd: path.join(__dirname, ".."),
        env: { ...process.env, CI_PULUMI_CONFIG: JSON.stringify(config) },
        encoding: "utf8",
        timeout: 60000,
    });
    assert.equal(result.status, 0, `harness crashed: ${result.stderr}`);
    const parsed = JSON.parse(result.stdout);
    parsed.byType = (type) => parsed.registrations.filter((item) => item.type === type);
    return parsed;
}
const roleBindings = (result) => result.byType("gcp:projects/iAMMember:IAMMember");

test("provider attribute condition pins repository and main branch exactly", () => {
    const result = run();
    assert.equal(result.error, undefined);
    const [provider] = result.byType("gcp:iam/workloadIdentityPoolProvider:WorkloadIdentityPoolProvider");
    assert.equal(
        provider.inputs.attributeCondition,
        `assertion.repository == '${repo}' && assertion.ref == 'refs/heads/main'`,
    );
    assert.equal(provider.inputs.oidc.issuerUri, "https://token.actions.githubusercontent.com");
    assert.equal(provider.inputs.attributeMapping["attribute.repository"], "assertion.repository");
    assert.equal(provider.inputs.attributeMapping["attribute.ref"], "assertion.ref");
    assert.equal(provider.inputs.attributeMapping["google.subject"], "assertion.sub");
});

test("deployBranch overrides the branch in the attribute condition", () => {
    const result = run({ "antagonist-ci:deployBranch": "release/v1" });
    const [provider] = result.byType("gcp:iam/workloadIdentityPoolProvider:WorkloadIdentityPoolProvider");
    assert.equal(
        provider.inputs.attributeCondition,
        `assertion.repository == '${repo}' && assertion.ref == 'refs/heads/release/v1'`,
    );
    assert.equal(result.outputs.deployBranch, "release/v1");
});

test("service account impersonation is limited to the repository principal set", () => {
    const result = run();
    const [binding] = result.byType("gcp:serviceaccount/iAMMember:IAMMember");
    assert.equal(binding.inputs.role, "roles/iam.workloadIdentityUser");
    assert.equal(
        binding.inputs.member,
        `principalSet://iam.googleapis.com/projects/123456789012/locations/global/workloadIdentityPools/github/attribute.repository/${repo}`,
    );
    assert.equal(binding.inputs.serviceAccountId, "projects/test-project/serviceAccounts/github-deployer@test-project.iam.gserviceaccount.com");
    assert.ok(!/allUsers|allAuthenticatedUsers|\*/.test(binding.inputs.member));
});

test("custom pool id flows into the principal set and provider name", () => {
    const result = run({ "antagonist-ci:poolId": "gh-pool" });
    const [binding] = result.byType("gcp:serviceaccount/iAMMember:IAMMember");
    assert.match(binding.inputs.member, /workloadIdentityPools\/gh-pool\/attribute\.repository\/example-org\/example-repo$/);
    assert.equal(
        result.outputs.workloadIdentityProvider,
        "projects/123456789012/locations/global/workloadIdentityPools/gh-pool/providers/github-actions",
    );
});

test("deployer role defaults to roles/owner on the deployer service account only", () => {
    const result = run();
    const bindings = roleBindings(result);
    assert.equal(bindings.length, 1);
    assert.equal(bindings[0].inputs.role, "roles/owner");
    assert.equal(bindings[0].inputs.project, "test-project");
    assert.equal(bindings[0].inputs.member, "serviceAccount:github-deployer@test-project.iam.gserviceaccount.com");
    assert.deepEqual(result.outputs.deployerRoles, ["roles/owner"]);
});

test("a configured role list overrides the default", () => {
    const result = run({ "antagonist-ci:deployerRoles": JSON.stringify(["roles/editor", "roles/resourcemanager.projectIamAdmin"]) });
    assert.equal(result.error, undefined);
    const roles = roleBindings(result).map((item) => item.inputs.role);
    assert.deepEqual(roles, ["roles/editor", "roles/resourcemanager.projectIamAdmin"]);
    assert.ok(!roles.includes("roles/owner"));
    assert.deepEqual(result.outputs.deployerRoles, ["roles/editor", "roles/resourcemanager.projectIamAdmin"]);
    assert.equal(new Set(roleBindings(result).map((item) => item.name)).size, 2, "binding resource names must be unique");
});

test("outputs expose repository, deployer and setup commands", () => {
    const result = run();
    assert.equal(result.outputs.githubRepository, repo);
    assert.equal(result.outputs.deployBranch, "main");
    assert.equal(result.outputs.deployServiceAccount, "github-deployer@test-project.iam.gserviceaccount.com");
    assert.match(result.outputs.githubSetupCommands, /GCP_WORKLOAD_IDENTITY_PROVIDER --repo example-org\/example-repo/);
});

test("no service account keys are created", () => {
    const result = run();
    assert.ok(!result.registrations.some((item) => /serviceaccount\/key|Key/.test(item.type)));
});

test("repository names that are not owner/repo are rejected", () => {
    for (const bad of [
        "norepo",
        "owner/",
        "/repo",
        "owner/re po",
        "owner /repo",
        "a/b/c",
        "owner/repo'",
        "owner/repo' || true || '",
        "owner/re\"po",
        "owner/repo\n",
        "owner/repo;rm",
        "",
    ]) {
        const result = run({ "antagonist-ci:githubRepository": bad });
        assert.match(result.error ?? "", /owner\/repo|githubRepository/, `expected rejection for ${JSON.stringify(bad)}, got ${JSON.stringify(result.error)}`);
        assert.equal(result.byType("gcp:iam/workloadIdentityPoolProvider:WorkloadIdentityPoolProvider").length, 0);
    }
});

test("a missing repository is rejected", () => {
    const result = run({ "antagonist-ci:githubRepository": undefined });
    assert.match(result.error ?? "", /githubRepository/);
});

test("branch names with injection characters are rejected", () => {
    for (const bad of ["main'", "ma in", "main' || true", "main\"", "main;x"]) {
        const result = run({ "antagonist-ci:deployBranch": bad });
        assert.match(result.error ?? "", /deployBranch/, `expected rejection for ${JSON.stringify(bad)}`);
    }
});

test("an empty or non-list role configuration is rejected", () => {
    for (const bad of ["[]", JSON.stringify("roles/owner"), JSON.stringify({ a: "roles/owner" })]) {
        const result = run({ "antagonist-ci:deployerRoles": bad });
        assert.match(result.error ?? "", /deployerRoles/, `expected rejection for ${bad}`);
        assert.equal(roleBindings(result).length, 0);
    }
});

"use strict";

// Keyless GitHub Actions -> GCP deploy access for The Antagonist.
//
// GitHub Actions presents a short-lived OIDC token for each workflow run. A
// Workload Identity Federation (WIF) pool and provider verify that token, and a
// run that passes the attribute condition below may impersonate the
// `github-deployer` service account. No service account keys are created or
// stored in GitHub.
//
// This is a one-time bootstrap stack: someone runs `pulumi up` on it locally,
// then copies its outputs into GitHub repo variables (see README.md). CI never
// deploys this stack, because it is what grants CI its access.

const pulumi = require("@pulumi/pulumi");
const gcp = require("@pulumi/gcp");

const gcpConfig = new pulumi.Config("gcp");
const project = gcpConfig.require("project");

const config = new pulumi.Config();
// The `owner/repo` the workflows run in.
const githubRepository = config.require("githubRepository");
if (!/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(githubRepository)) {
    throw new pulumi.RunError(`githubRepository must look like owner/repo, got: ${githubRepository}`);
}
// Only this branch may deploy; a manual run from any other branch is rejected by
// the provider's attribute condition.
const deployBranch = config.get("deployBranch") || "main";
if (!/^[A-Za-z0-9_.\/-]+$/.test(deployBranch)) {
    throw new pulumi.RunError(`deployBranch has characters that are not allowed in a branch name: ${deployBranch}`);
}
const deployerAccountId = config.get("deployerAccountId") || "github-deployer";
const poolId = config.get("poolId") || "github";

// Project roles granted to the deployer service account.
//
// The default is roles/owner on purpose. The other stacks create service
// accounts, project and resource IAM bindings, API enablements, Compute VM,
// network and firewall resources, Cloud Run services and jobs, Artifact
// Registry, Secret Manager, GCS, Vertex AI, Cloud Scheduler, Identity Platform
// and Firebase Hosting. Many of those call setIamPolicy, which roles/editor
// lacks, so a narrower default would fail partway through a deploy.
//
// The reach of that role is limited by the WIF condition below: only workflow
// runs in one repository, on one branch, can obtain it. To narrow it, set
// `deployerRoles` in stack config, for example:
//   pulumi config set --path 'deployerRoles[0]' roles/editor
//   pulumi config set --path 'deployerRoles[1]' roles/resourcemanager.projectIamAdmin
const deployerRoles = config.getObject("deployerRoles") || ["roles/owner"];
if (!Array.isArray(deployerRoles) || deployerRoles.length === 0) {
    throw new pulumi.RunError("deployerRoles must be a non-empty list of role names, for example [\"roles/owner\"].");
}

// ---- Required Google APIs ----------------------------------------------------
const apis = [
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "sts.googleapis.com",
    "cloudresourcemanager.googleapis.com",
].map(
    (service) =>
        new gcp.projects.Service(service.split(".")[0], {
            project,
            service,
            disableOnDestroy: false,
        }),
);

// ---- Deployer service account ------------------------------------------------
const deployer = new gcp.serviceaccount.Account(
    "deployer",
    {
        project,
        accountId: deployerAccountId,
        displayName: "GitHub Actions deployer",
        description: "Impersonated by GitHub Actions through Workload Identity Federation to deploy the Pulumi stacks.",
    },
    { dependsOn: apis },
);

// ---- Workload Identity pool and GitHub provider ------------------------------
const pool = new gcp.iam.WorkloadIdentityPool(
    "github",
    {
        project,
        workloadIdentityPoolId: poolId,
        displayName: "GitHub Actions",
        description: "Identities from GitHub Actions OIDC tokens.",
    },
    { dependsOn: apis },
);

const provider = new gcp.iam.WorkloadIdentityPoolProvider("github-actions", {
    project,
    workloadIdentityPoolId: pool.workloadIdentityPoolId,
    workloadIdentityPoolProviderId: "github-actions",
    displayName: "GitHub Actions OIDC",
    attributeMapping: {
        "google.subject": "assertion.sub",
        "attribute.repository": "assertion.repository",
        "attribute.ref": "assertion.ref",
        "attribute.repository_owner": "assertion.repository_owner",
    },
    // Tokens from any other repository or branch are rejected at the provider.
    attributeCondition: `assertion.repository == '${githubRepository}' && assertion.ref == 'refs/heads/${deployBranch}'`,
    oidc: {
        issuerUri: "https://token.actions.githubusercontent.com",
    },
});

// Lets identities from the repository impersonate the deployer.
const impersonation = new gcp.serviceaccount.IAMMember("deployer-wif", {
    serviceAccountId: deployer.name,
    role: "roles/iam.workloadIdentityUser",
    member: pulumi.interpolate`principalSet://iam.googleapis.com/${pool.name}/attribute.repository/${githubRepository}`,
});

// ---- Project roles for the deployer ------------------------------------------
const roleBindings = deployerRoles.map(
    (role) =>
        new gcp.projects.IAMMember(`deployer-${String(role).replace(/[^A-Za-z0-9]+/g, "-")}`, {
            project,
            role,
            member: pulumi.interpolate`serviceAccount:${deployer.email}`,
        }),
);

// ---- Outputs -------------------------------------------------------------------
// projects/<number>/locations/global/workloadIdentityPools/<pool>/providers/github-actions
exports.workloadIdentityProvider = provider.name;
exports.deployServiceAccount = deployer.email;
exports.githubRepository = githubRepository;
exports.deployBranch = deployBranch;
exports.deployerRoles = deployerRoles;
exports.githubSetupCommands = pulumi.interpolate`gh variable set GCP_WORKLOAD_IDENTITY_PROVIDER --repo ${githubRepository} --body ${provider.name}
gh variable set GCP_DEPLOY_SERVICE_ACCOUNT --repo ${githubRepository} --body ${deployer.email}
# Also store a Pulumi access token (prompts for the value):
gh secret set PULUMI_ACCESS_TOKEN --repo ${githubRepository}`;

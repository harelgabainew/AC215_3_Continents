# CI bootstrap (Pulumi)

Pulumi JavaScript program (project `antagonist-ci`) that lets GitHub Actions deploy
the app's other Pulumi stacks to the GCP project `the-antagonist-513806` without
long-lived keys, using Workload Identity Federation (WIF). [index.js](index.js)
holds the resources; the stack config sits beside it.

This is a one-time bootstrap stack. CI never deploys it: someone with enough GCP
rights runs it locally once, and again only when changing the settings below. The
workflows consume its outputs only through repo variables.

## What `pulumi up` creates

- Four enabled APIs: `iam`, `iamcredentials`, `sts` and `cloudresourcemanager`.
- Service account `github-deployer`, which the workflows impersonate.
- Workload Identity pool `github` and OIDC provider `github-actions` (issuer
  `https://token.actions.githubusercontent.com`). The provider's attribute
  condition admits only:

  ```
  assertion.repository == '<repo>' && assertion.ref == 'refs/heads/<branch>'
  ```

  The branch defaults to `main`, so manual runs from other branches are rejected.
- A `roles/iam.workloadIdentityUser` binding on the service account for that repo.
- Project roles for the service account. The default is `roles/owner`. The stacks
  create service accounts, project and resource IAM bindings, APIs, Compute VMs,
  networks and firewalls, Cloud Run services and jobs, Artifact Registry, Secret
  Manager, GCS, Vertex AI, Cloud Scheduler, Identity Platform and Firebase Hosting.
  Many of those need `setIamPolicy`, which `roles/editor` lacks. The blast radius is
  limited by the WIF condition: only the configured repo and branch can obtain a
  token for the account.

## First-time setup

1. Create the stack and apply it:

   ```sh
   cd infra/ci/pulumi
   npm install
   pulumi stack init pamelafahimhlaing-gmail-com-org/dev
   pulumi up
   ```

2. Run the GitHub setup commands the stack prints. They set the repo variables
   `GCP_WORKLOAD_IDENTITY_PROVIDER` and `GCP_DEPLOY_SERVICE_ACCOUNT` with `gh`, and
   remind you about the secret in the next step:

   ```sh
   pulumi stack output githubSetupCommands
   ```

3. Create a Pulumi access token in Pulumi Cloud and store it as a repo secret:

   ```sh
   gh secret set PULUMI_ACCESS_TOKEN --repo <owner>/<repo>
   ```

4. Optionally set the repo variable `PULUMI_ORG` to the Pulumi organization that
   owns the stacks.

## Configuration

Namespace `antagonist-ci`.

| Key | Default | Notes |
| --- | --- | --- |
| `githubRepository` | required | `owner/repo`; the `dev` stack uses `harelgabainew/AC215_3_Continents` |
| `deployBranch` | `main` | Only this branch can authenticate |
| `deployerAccountId` | `github-deployer` | Service account id |
| `poolId` | `github` | Workload Identity pool id |
| `deployerRoles` | `["roles/owner"]` | Project roles granted to the service account |

## Changing the setup

Switch the repo or branch, then apply. This rewrites the provider condition and the
service account binding:

```sh
pulumi config set githubRepository owner/repo
pulumi config set deployBranch <branch>
pulumi up
```

Narrow the roles, then apply:

```sh
pulumi config set --path 'deployerRoles[0]' roles/editor
pulumi config set --path 'deployerRoles[1]' roles/resourcemanager.projectIamAdmin
pulumi up
```

Narrowing can make some stacks fail with permission errors. Add roles back as
needed.

## Cautions

- Pool and provider deletions are soft for 30 days in GCP, so their ids cannot be
  reused right after a `pulumi destroy`. Pick new `poolId` values or wait.
- Changing `githubRepository` or `deployBranch` takes effect for CI only after
  `pulumi up` here; the repo variables do not need to change.

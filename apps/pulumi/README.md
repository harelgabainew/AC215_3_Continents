# Web Firebase Hosting deployment (Pulumi)

Deployment evidence: https://the-antagonist-513806.web.app served the app and its
`/app-config.json` pointed to the API on November 11, 2026. The
[cloud record](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
also shows Google sign-in and readiness, not a browser verdict screenshot.
These are dated observations, not a fresh availability check.

Pulumi JavaScript program (project `antagonist-web`) that deploys
[apps/web](../web/README.md) to Firebase Hosting on the project's existing default
site `the-antagonist-513806`, served at:

- https://the-antagonist-513806.web.app
- https://the-antagonist-513806.firebaseapp.com

[index.js](index.js) holds configuration and resources;
[deploy-hosting.mjs](deploy-hosting.mjs) uploads the site through the Firebase
Hosting REST API. The Firebase CLI is not used.

## What `pulumi up` does

1. **Reads the other stacks.** The [auth stack](../../services/auth/pulumi/README.md)'s
   `firebaseConfig` and the [API stack](../../services/api/pulumi/README.md)'s `url`.
2. **Checks and builds the web app locally** (`build` command): `npm ci --no-audit --no-fund &&
   npm run check` in `apps/web`. Contracts, formatting, lint, types and unit tests
   must pass before the production build writes the static export to
   `apps/web/dist/client`. It runs when the check-gate version or web sources change: a SHA-256 of
   every file under `apps/web` (including `package-lock.json`), skipping installed
   packages, build output, caches, test results and screenshot baselines.
3. **Deploys to Hosting** (`deploy` command): `node deploy-hosting.mjs` creates a
   Hosting version, uploads the files Hosting doesn't already have (gzipped,
   addressed by hash), finalizes the version and releases it. It runs when the web
   sources, the runtime config or the script change.
4. **Adds the runtime config** `/app-config.json` to the deployed site:

   ```json
   {
     "apiBaseUrl": "https://antagonist-api-….run.app",
     "firebase": {
       "apiKey": "…",
       "authDomain": "the-antagonist-513806.web.app",
       "projectId": "the-antagonist-513806",
       "appId": "…"
     }
   }
   ```

   The web app reads exactly this shape at startup. `apiBaseUrl` is the API
   stack's URL without a trailing slash. All of it is public: the API key only
   identifies the project to Firebase.

No Hosting site is created: Firebase was already added to the project outside
Pulumi, and the default site exists. `pulumi destroy` removes nothing from
Hosting; the last release stays live.

### Sign-in domain

`authDomain` is the Hosting domain (`<site>.web.app`), not the auth stack's
`<project>.firebaseapp.com`. Firebase Hosting serves the sign-in handler
(`/__/auth/handler`) on every Hosting domain, and keeping it on the page's own
domain means browsers that block third-party storage don't break sign-in. The
auth stack already lists `<project>.web.app` in Identity Platform's authorized
domains; the OAuth client needs it too (see the manual prerequisite below).

### Why the browser calls the API directly

The browser calls the API's `run.app` URL from `apiBaseUrl`, not a same-origin
`/api` path. A Firebase Hosting rewrite to Cloud Run times out after 60 seconds,
and an analysis can take up to 310 seconds. The API allows any origin (CORS);
access is controlled by the Firebase ID token, not by origin.

### Serving config

Set by `deploy-hosting.mjs` on each version, mirroring
[apps/web/nginx.conf](../web/nginx.conf):

- `/_next/static/**` (hashed build assets): `Cache-Control: public,
  max-age=31536000, immutable`.
- Everything else (HTML, `/app-config.json`, `public/` files):
  `Cache-Control: no-cache`, so a new release is picked up on the next load.
- Clean URLs (`/page.html` is served as `/page`) and trailing slashes removed,
  matching the export's `<route>.html` file names.
- No rewrite to `/index.html`. The export has one page (`/`) and the app does no
  client-side routing, so unknown paths get the exported `404.html` with a 404
  status instead of the app.
- nginx sets no security headers, so none are added.

## Prerequisites

- Node.js 22.13+ (the web build requires it) and the Pulumi CLI, logged in to
  Pulumi Cloud.
- `gcloud auth application-default login`, with a quota project set
  (`gcloud auth application-default set-quota-project the-antagonist-513806`). The
  stack sets `gcp:userProjectOverride` and `gcp:billingProject`, and the deploy
  script sends the project as `x-goog-user-project`, because the Hosting API needs
  a quota project when called with user credentials.
- Firebase Hosting Admin (`roles/firebasehosting.admin`) or Project Owner. The
  Firebase Hosting API (`firebasehosting.googleapis.com`) must be enabled; adding
  Firebase to the project normally enables it.
- The auth and API stacks deployed.

The deploy uses an access token from your application-default credentials. It is
passed to the script only through its environment, stored encrypted in the
stack state and never printed.

## Deploy

Check the web app first (contracts, formatting, lint, types, tests and build).
The Pulumi build repeats this gate before uploading a changed source build;
browser, security and integration acceptance remain separate CI/release checks:

```sh
cd apps/web && npm ci && npm run check
```

Then, from this directory:

```sh
npm ci
pulumi stack init pamelafahimhlaing-gmail-com-org/dev
pulumi up
```

`Pulumi.dev.yaml` already sets the project and the auth and API stack names.

`pulumi up` runs `npm ci` in `apps/web`, which replaces its `node_modules`.
When nothing has changed, it still shows an update to `deploy`: the access token
in its environment is new on every run. That update only re-prints the current
release; nothing is uploaded or released.

## OAuth client configuration (manual prerequisite)

1. **OAuth client.** Because `authDomain` is the `web.app` domain, add to the web
   OAuth client (**APIs & Services → Credentials**, the client set in the auth
   stack's `googleClientId`):
   - authorized JavaScript origin `https://the-antagonist-513806.web.app`;
   - authorized redirect URI
     `https://the-antagonist-513806.web.app/__/auth/handler`.

   A missing redirect URI causes `redirect_uri_mismatch`. Sign-in was recorded
   for the shared site on November 11; this remains a prerequisite for a new
   site/client, not an uncompleted claim about that recorded deployment.

## Rollback

- **Firebase console → Hosting → release history**, then *Rollback* on an
  earlier release. This takes effect immediately. The next `pulumi up` that
  changes the site deploys over it.
- Or check out an older commit and run `pulumi up` here.
- After a cutover with `apiUrlOverride`, `pulumi config rm apiUrlOverride` and
  `pulumi up` serve the API stack's URL again. Only `/app-config.json` changes.

## Configuration

| Key | Default | Notes |
| --- | --- | --- |
| `gcp:project` | required | Target project |
| `gcp:userProjectOverride`, `gcp:billingProject` | `true`, the project | Quota project for user credentials |
| `authStack` | required | Fully qualified auth stack name; provides `firebaseConfig` |
| `apiStack` | required | Fully qualified API stack name; provides `url` |
| `apiUrlOverride` | unset | An `https://` origin the site calls instead of the API stack's `url`, such as the GKE copy's `gkeUrl` ([infra/gke-apps](../../infra/gke-apps/pulumi/README.md)) |
| `siteId` | the project ID | Existing Hosting site (the default site's ID is the project ID) |
| `webDir` | `../web` | The `apps/web` directory, relative to this one |

Outputs:

- `url` and `altUrl`: `https://<site>.web.app` and `https://<site>.firebaseapp.com`;
- `apiUrl`: the API URL the site calls;
- `apiUrlSource`: `apiStack`, or `apiUrlOverride` while the override is set;
- `appConfig`: the served `/app-config.json`;
- `release`: the Hosting release name, e.g. `sites/<site>/releases/<id>`.

## Operations and cost

- Firebase Hosting's free tier (Spark and Blaze) includes 10 GB of storage and
  360 MB/day of data transfer. Every release keeps its version; old versions
  count towards storage until deleted; the release storage settings in the
  Hosting dashboard can limit how many are kept.
- Firebase console → Hosting shows releases, the files of each version and usage.
- The `run.app` API calls are billed in the API stack (Cloud Run), not here.

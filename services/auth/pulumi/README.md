# Auth Google Cloud deployment (Pulumi)

Deployment evidence: the `dev` stack API's sign-in gate (401 without a token,
200 with an allowlisted Firebase token) was recorded November 11, 2026 in the
[cloud record](../../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md).
This is not a new sign-in check or acceptance by every allowlisted account.

Pulumi JavaScript program (project `antagonist-auth`) that sets up Firebase
Authentication (Identity Platform) with **Google sign-in only**, and owns the access policy
for Google accounts that may use the API. [index.js](index.js) holds configuration
and resources.

## How sign-in and access work

1. The frontend signs the user in with Google through the Firebase JS SDK
   (`signInWithPopup(auth, new GoogleAuthProvider())`).
2. Firebase issues an **ID token**: a JWT signed by Google, valid for one hour,
   refreshed automatically by the SDK (`await user.getIdToken()`).
3. The frontend calls the API with `Authorization: Bearer <ID token>`.
4. The API verifies the token (signature against Google's published keys, issuer
   `https://securetoken.google.com/<project>`, audience `<project>`, expiry), then
   requires `email_verified=true` and the Google provider. With `accessPolicy=public`,
   every such account is admitted; `allowlist` additionally requires `allowedEmails` membership.

Any Google account can complete step 1 and get a token. The hosted `dev` config
uses **`accessPolicy: public`**. Sign-in is still required and saved jobs stay private
to their owner. To restrict a deployment again, set `accessPolicy` to `allowlist`
and configure its emails:

```sh
pulumi config set accessPolicy allowlist
pulumi config set --path 'allowedEmails[0]' someone@gmail.com
pulumi config set --path 'allowedEmails[1]' another@gmail.com
pulumi up
```

The policy and list are published as `accessPolicy` and `allowedEmails` outputs for the API stack to read.
Emails are stored lowercased.

### API side

The API enforces this when its stack sets `authStack` (see the
[API stack README](../../api/pulumi/README.md)):

- The API stack passes `AUTH_MODE=firebase`, `FIREBASE_PROJECT_ID` (this stack's
  `audience`), `AUTH_ACCESS_POLICY` and `AUTH_ALLOWED_EMAILS` to the API.
- [main.py](../../api/src/antagonist_api/main.py) applies
  [auth.py](../../api/src/antagonist_api/auth.py) to `/api/v1/ready`,
  `/api/v1/examples` and `/api/v1/analyze`:
  - no token, or an invalid or expired one: 401 with `WWW-Authenticate: Bearer`;
  - an unverified/non-Google account, or an email outside an enabled allowlist: 403;
  - Google's signing keys unreachable: 503.
- `/api/v1/health` and the generated `/docs`, `/redoc` and `/openapi.json` have
  no application-layer sign-in check.
- The API service allows unauthenticated invocation at the Cloud Run IAM layer.
  Cloud Run's IAM check accepts only Google identity tokens for granted accounts
  and would reject every Firebase token before the app saw it, so the app's own
  check replaces it.

Changing the access policy/list is `pulumi up` here, then `pulumi up` in the API stack.
Main releases automate this sequence and then refresh GKE, which copies the API environment. The
environment variable changes, so a new API revision rolls out.

### Optional extra gates

- **OAuth consent screen in Testing mode:** while the consent screen's publishing
  status is *Testing*, only the Google accounts listed under *Test users* (up to
  100) can sign in at all. This blocks other accounts at Google's sign-in page, in
  addition to the API allowlist. Users see an "unverified app" notice.
- **Blocking function:** an Identity Platform `beforeCreate`/`beforeSignIn`
  function can reject accounts that aren't on the list before Firebase creates the
  user or issues a token. It needs a public Cloud Run function; not set up here.

## What `pulumi up` manages

- The Identity Platform, Secure Token, Firebase Management and API Keys APIs (left
  enabled on destroy).
- **Identity Platform config** (adopted with `pulumi import`, kept on destroy):
  - email/password, anonymous and phone sign-in off;
  - one account per email;
  - user sign-up allowed;
  - authorized domains `<project>.firebaseapp.com`, `<project>.web.app`,
    `localhost` plus `authorizedDomains`.
- **Google sign-in provider** (`google.com`), using your OAuth client.
- **Firebase web app** `antagonist-web`. Its config (`firebaseConfig` output) goes
  into the frontend. The `apiKey` in it identifies the project to Firebase; it is
  not a secret.

Firebase itself was already added to the project outside Pulumi, so this stack
only references it.

## One-time setup: OAuth client (console only)

Google sign-in needs a web OAuth client. Google offers no API to create one for an
external app, so create it in the console (project `the-antagonist-513806`):

1. **APIs & Services → OAuth consent screen:**
   - user type *External*;
   - app name, support email and developer contact;
   - scopes `openid`, `email`, `profile`;
   - in *Testing* mode, add the allowed accounts as test users (see above).
2. **APIs & Services → Credentials → Create credentials → OAuth client ID:**
   - type *Web application*;
   - authorized JavaScript origins: `https://the-antagonist-513806.firebaseapp.com`,
     `https://the-antagonist-513806.web.app`, `http://localhost` and
     `http://localhost:5001`;
   - authorized redirect URIs:
     `https://the-antagonist-513806.firebaseapp.com/__/auth/handler` and
     `https://the-antagonist-513806.web.app/__/auth/handler`. The deployed frontend
     ([apps/pulumi](../../../apps/pulumi/README.md)) uses the `web.app` domain as its
     `authDomain`, so sign-in stays on the site's own domain.
3. Copy the client ID and secret into the stack config (next section). Add the
   frontend's origin to the client and to `authorizedDomains` when it has one.

## Deploy

```sh
npm ci
pulumi stack init pamelafahimhlaing-gmail-com-org/dev

# Adopt the existing Identity Platform config (once per stack)
pulumi import gcp:identityplatform/config:Config auth projects/the-antagonist-513806/config \
  --generate-code=false --protect=false --yes

pulumi config set googleClientId <client-id>.apps.googleusercontent.com
pulumi config set --secret googleClientSecret <client-secret>
pulumi config set accessPolicy allowlist
pulumi config set --path 'allowedEmails[0]' <you>@gmail.com

pulumi preview     # review the changes to the imported config before applying
pulumi up
```

Prerequisites:

- Node.js 20+ and the Pulumi CLI, logged in to Pulumi Cloud.
- `gcloud auth application-default login`, with a quota project set. The stack
  sets `gcp:userProjectOverride` and `gcp:billingProject`, because the Identity
  Platform and Firebase APIs need one when called with user credentials.
- Project Owner, or Firebase Admin plus Identity Platform Admin.

## Test sign-in with the local helper

```sh
node token-helper.js        # then open http://localhost:5001
```

It serves a local page that signs in with Google using this stack's
`firebaseConfig` and shows the ID token and its claims. Set `API_URL` to get a
ready-made `curl` line. Tokens are bearer credentials: don't paste them anywhere
shared.

## Configuration

| Key | Default | Notes |
| --- | --- | --- |
| `gcp:project` | required | Target project |
| `gcp:userProjectOverride`, `gcp:billingProject` | `true`, the project | Quota project for user credentials |
| `googleClientId` | required | Web OAuth client ID |
| `googleClientSecret` | required (secret) | Web OAuth client secret |
| `accessPolicy` | `allowlist` | `public` admits any verified Google account; checked-in `dev` uses public |
| `allowedEmails` | empty | Used under `allowlist`; empty admits no one (warning) |
| `authorizedDomains` | empty | Extra domains allowed to host sign-in, e.g. the frontend's |
| `webAppName` | `antagonist-web` | Firebase web app display name |

Outputs:

- `projectId`;
- `issuer` and `audience`, for the API's token check;
- `accessPolicy`, `allowedEmails`, `authorizedDomains` and `googleProvider`;
- `firebaseConfig`: `apiKey`, `authDomain`, `projectId` and `appId`, for the
  frontend.

## Operations and cost

- Google sign-in on Identity Platform is free up to 50,000 monthly active users.
- Users appear under **Firebase console → Authentication → Users**. Removing an
  email from `allowedEmails` under the `allowlist` policy stops API access once both stacks are updated
  (`pulumi up` here, then in the API stack). Tokens already issued stay valid for
  up to an hour but are refused by the allowlist check. It doesn't delete the
  Firebase user; disable or delete that in the console if needed.
- `pulumi destroy` removes the Google provider and the web app (which breaks the
  frontend's config). The Identity Platform config and existing users are kept.

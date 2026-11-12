# Sharing the temporary OpenAI Sites preview

**Current-use note · November 12, 2026.** This is the dated temporary Sites
preview procedure, not the current cloud deployment guide. Firebase Hosting,
Cloud Run API/RAG/ERE, Google sign-in and a live factual API result are recorded
in the [November 11 cloud evidence](../../docs/milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md).
That record does not establish a newer Sites publication or current tunnel
availability. The original November 5 publication and November 6 compatibility
warning below remain unchanged.

The verified existing Site is **Antagonist**, owned by Harel, with public audience:
https://evidence-forum-antagonist.harelgabai.chatgpt.site

Site ID: `appgprj_6ab4fb9d28ec8191b2b150afa772fd16`.
The hosted frontend has a separate Sites source repository. A GitHub main push
does not publish a Sites version. Preserve that Site ID and audience on updates.

**November 6 compatibility note:** the local application now uses contract 0.10.0
and includes ERE statistical context. The last verified Sites publication below
uses the earlier argument frontend; it has not been republished for this change.
Deploy a matching 0.10.0 Sites frontend before pointing it at the updated API;
a working tunnel alone does not establish contract compatibility. The internal
ERE endpoint requires no additional public route, because its result travels
inside the existing `/api/v1/analyze` response.

## Temporary live preview

The frontend is hosted by Sites. Its server-side proxy reaches a temporary
Cloudflare connection, then `scripts/share_preview_gateway.py`, then the existing
Compose web/API/RAG/FRED/Jev path. Jev and FRED keys remain on the local API.
Only the four explicit `/api/v1` routes in the gateway are exposed. The tunnel
endpoint requires a random shared token; it is never a browser credential.

Keep the host computer, Docker, gateway and tunnel running while sharing. If they
stop, the hosted UI remains available but analysis reports an unavailable backend.
This preview does not establish a completed cloud backend deployment for MS3.

The gateway permits two concurrent analyses and 20 analysis attempts per hour
across shared visitors. It caches successful readiness for 60 seconds to avoid a
paid provider probe on every page load. Successful factual responses are preserved;
connection failures and limits are explicit. Local port 5175 is unaffected.

## Start or restore a connection

1. Start and validate the usual Compose stack using [startup](startup.md).
2. Use a fresh random token of at least 32 characters. Supply it only at the
   gateway's hidden prompt, and configure the same value as a Sites runtime secret.
3. Run the gateway with the API's locked dependencies. On the host:
   `uv run --project services/api --locked python scripts/share_preview_gateway.py`.
   For the verified Docker setup, use the current API runtime image, mount the
   repository `scripts/` read-only at `/preview`, join `the-antagonist_default`,
   publish only `127.0.0.1:5180:5180`, and run Python interactively with:
   `/preview/share_preview_gateway.py --host 0.0.0.0 --port 5180 --upstream http://web:8080`.
   The token is read at a hidden prompt, not passed in arguments or stored in Git.
4. Start `cloudflared tunnel --url http://127.0.0.1:5180 --protocol http2 --no-autoupdate`.
   Use the origin printed by that process. The initial validation used cloudflared
   2026.10.7 with its official release SHA256 verified before execution.
5. Set `ANTAGONIST_API_ORIGIN` and `ANTAGONIST_PREVIEW_TOKEN` as server-side secrets
   on the existing Site. Publish the matching Sites source/archive to apply them.
6. Verify an unauthenticated tunnel request returns 401, then test the real argument
   through the OpenAI Site, including selecting another subclaim's evidence.

Temporary tunnel hostnames change on restart. Update the Site's origin and token
and redeploy after restarting the connection. Existing source credentials are
short-lived: obtain fresh Sites repository access when publishing. Credentials,
expanded environments and private headers must not enter source, logs or reports.

Stop sharing by stopping the tunnel and gateway. Preserve the normal Compose
stack and its volumes. For Pam's separately recorded permanent deployment,
use the [cloud stack guides](../README.md#cloud-operations), not this bridge.

[Cloudflare Quick Tunnel documentation](https://developers.cloudflare.com/tunnel/get-started/quick-tunnels/)
describes the temporary lifetime and lack of uptime guarantees.

## Verified publication — November 5, 2026

Sites version **4**, source commit `a5df21413ef3fd9a35a214c48f511faa81b2f682`,
was published successfully at the existing URL. Its frontend was copied from
school repository commit `db80200924a7ac39ac378c25d97e81610ae7656b`, with the
Sites-specific Worker proxy and hosting configuration in the separate source repo.

Validation: 80 Sites frontend/proxy tests, TypeScript, contract drift and production
build passed; all nine gateway unit tests passed. The public URL passed the real
desktop browser smoke (`apps/web/tests/e2e/argument-live.spec.mjs`): Jev extracted
the two default claims, FRED verification returned REFUTED then SUPPORTED, the
relationship factual gate failed, ERE remained unassessed, and opening C2 displayed
Unemployment Rate evidence. This is one live example, not an accuracy evaluation.
The gateway's unauthenticated endpoint rejects access; provider keys remain local.

To repeat the live check against the published Site with the pinned browser image:

```powershell
docker run --rm --init --ipc=host --env LIVE_ARGUMENT_SMOKE=1 --env PLAYWRIGHT_BASE_URL=https://evidence-forum-antagonist.harelgabai.chatgpt.site antagonist-browser-tests npm run test:browser -- --grep 'opt-in real' --project desktop
```

Build that image using the [test guide](../../tests/README.md) first. This check
uses real providers and counts against the shared preview quota.

# Credentials

Each teammate configures their own permitted FRED key in the ignored repository-root
`.env` as `FRED_API_KEY`. Compose supplies it to the analysis API at runtime.
Never redistribute one developer's key or place it in frontend variables.

`.gitignore` excludes local environment files; `.dockerignore` excludes them
from image build contexts. The browser sends claims through same-origin `/api`
and does not need provider credentials. Keep keys out of commits, build arguments,
screenshots and shared logs.

After changing the key, recreate the API with `docker compose up -d api` and
restart web if the API container address changed. Check `/api/v1/ready` to exercise
the provider path. Do not print the configured value while diagnosing failures.

If a key is exposed, revoke/replace it with its provider and review where it was
published. A dedicated sentinel-secret rehearsal remains unrecorded; this guide
does not claim that every historical log or artifact has been audited.

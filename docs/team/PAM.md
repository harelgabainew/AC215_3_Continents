# Pam — workstream

**Current workstream · reconciled November 12, 2026.** See the [team allocation](README.md)
and [MS3 task board](../PROJECT_TRACKER.md#4-ms3-task-board).

Pam owns cloud training execution, pipeline/deployment configuration,
identities/access, versioned artifact hosting, operational logs and rollback.
Harel and Martin supply model/application code, locked entrypoints, data/artifact
contracts, small smoke inputs and resource expectations. Return actual workflow/run
IDs, endpoint/revision identity, invocation instructions and log access as they exist.

The current local stack already has a separate Chroma server, structured logs and
contract 0.10.0 with Jev argument extraction and independent factual results. Use the
[current runbooks](../../infra/runbooks/README.md) for startup and model restoration;
the October 18 handoff below is historical, including its older topology/version
statements and then-open acceptance. No cloud run or independent acceptance is
created by this documentation update.

## November 11 cloud delivery

Pam's [deployment record](../milestones/ms3/evidence/cloud-deploy-2026-11-11/README.md)
documents Cloud Run API/RAG/ERE, Chroma VM, successful ingestion, Firebase
sign-in/Hosting, live API readiness and a supported FRED-backed result,
correlated API/RAG logs, and a successful Vertex ERE snapshot/selection/validation
pipeline whose bundle loaded in ERE. Stack READMEs and run/revision identities
are linked there.

The cloud MiniLM reranker is off. W&B-tracked MiniLM training on Vertex AI was
completed on November 12 ([training record](../milestones/ms3/evidence/reranker-vertex-ai-2026-11-12/README.md));
its weights are not deployed. Dashboards/alerts, rollback/recovery acceptance, independent setup and a cloud
ERE diagnostic request remain open. Pipeline GCS publication does not complete
the separate DVC candidate handoff below. No build-source commit or teammate
acceptance is inferred from deployed image identities.

## Argument integration deployment handoff

The API now requires backend-only `JEV_API_KEY` and `FRED_API_KEY`; provision both
and outbound Jev/RAG/FRED access. Ship the API and frontend together on contract0.10.0.
The regex grounder is retired; rollback is a coordinated release revert, not a
provider toggle. Follow [credentials](../../infra/runbooks/credentials.md) and
[current architecture](../architecture/argument-verification-flow.md). Selected
local and cloud factual checks are recorded; independent setup and complete
rollout acceptance remain open.

## ERE deployment handoff — November 6

The optional internal `services/ere` container serves a read-only verified bundle,
with no FRED/Jev credentials or request-time fitting. Mount its three selection
files and set API `ERE_API_URL` to the internal service address. Publish API and
frontend together; the browser uses the existing analysis route. ERE readiness
checks the artifact while API factual checks remain available if ERE is offline.
The later cloud delivery above supplies identities/authentication, bundle hosting
and correlated logs; independent artifact recovery, full ERE request verification
and rollout/rollback acceptance remain open. Local tests alone establish none of them.

The current local bundle is `artifacts/ere/martin-pilot-2026-11-06/selection`;
its source histories are in the sibling `history` directory. Preserve both for
reproduction and publish an ERE-specific pointer only after remote recovery is
verified; do not replace the Chroma pointer. Exact hashes and limits are in the
[stage 1 record](../milestones/ms3/evidence/ere-stage1-2026-11-06/README.md), with
[application evidence](../milestones/ms3/evidence/ere-stage3-2026-11-06/README.md)
separate from cloud release. The result is an in-sample diagnostic, not evaluated
forecasting or a causal verdict.

## Data versioning handoff

**Assigned by Harel on November 4, 2026: complete cloud data versioning later.**
Harel requested local tooling and verification now; authentication, publication
and remote recovery remain Pam's follow-up. This is an assigned task, not a record
of Pam's acceptance or a completed upload.

The [data inventory](../data-inventory.md) identifies every inspected dataset and
artifact class. [Data versioning](../../data/README.md) separates Git source data
from DVC bulk outputs. The prepared local DVC workspace on Harel's machine is
`artifacts/data-versioning-local/`, ignored by Git. It holds three candidates:

| Candidate | DVC directory MD5 | Files / bytes |
|---|---|---|
| Current stopped Chroma snapshot and manifest | `0b6b680a68b78370d344d7d632919b48.dir` | 16 / 19,836,556 |
| Selected runtime reranker, unchanged weights | `72f56dafd39cf400f1a9b227118aa6d6.dir` | 8 / 91,581,803 |
| Historical FRED responses and provenance manifest | `1cc8f42935565005d9e91f35890abbb6.dir` | 241 / 24,400,144 |

Local DVC add/push/pull into an independent empty cache restored all 265 files
with matching SHA256 hashes. Restored Chroma/RAG HTTP readiness and retrieval,
plus real-model CPU parity, passed using the existing encoder cache. This proves
local recovery; GCS has not been authenticated or verified in this work.

Pam's remaining work:

1. Confirm access to the existing `gs://dvc-the-antagonist/dvc` bucket and quota
   project `ac215-508919`. Configure individual Application Default Credentials
   using the [recovery runbook](../../infra/runbooks/restore.md#dvc-setup-and-access).
   Keep credentials outside Git and images; do not make the bucket public.
2. Obtain the prepared candidate directories and their three `.dvc` files from
   Harel. They are local handoff artifacts, not downloadable from main yet. If
   creating fresh snapshots instead, record their actual new manifests and hashes;
   do not reuse these IDs for different bytes. Preserve the selected model's
   attribution/release documents and the histories' acquisition/vintage metadata.
3. In that isolated DVC workspace, configure the existing GCS remote and run
   `dvc push -r gcs`. Verify the required objects exist. A status command alone
   is insufficient: the unauthenticated check printed a misleading in-sync message.
4. Copy only the candidate pointers into a fresh temporary DVC checkout with an
   initially empty cache, then `dvc pull -r gcs`. Check every restored file and
   repeat the isolated index/model validation. Record the actual command/run,
   checksums, counts, access identity and limitations; never include credentials.
5. After remote recovery passes, promote the matching outputs to the project:
   `data/index-backup/`, `artifacts/series-reranker-v1/` and a documented historical
   snapshot path under `data/`. Run `dvc add` for those exact targets. Keep bulk
   contents ignored and explicitly allow the model's `.dvc` pointer through the
   artifact ignore rule. Preserve the old backup's remote objects and Git history.
6. Refresh the source-data registry after reviewing the pointer changes, update
   recovery/inventory documentation and commit only the pointers, manifests and
   supporting code/docs. Publish those Git references after their GCS objects are
   recoverable. Close the task with the evidence in the [tracker](../PROJECT_TRACKER.md#4-ms3-task-board).

Do not upload `artifacts/` wholesale. It includes duplicate/retired/smoke models,
logs, image archives and a large vulnerability cache. Historical provider responses
are reproducibility inputs, not an approved all-catalog MS3 training corpus.

## October 18 runtime handoff

`RERANKER_MODE=active` is now the default (`shadow` compares, `off` rolls back).
RAG alone mounts `artifacts/` read-only and loads MiniLM once. The API model paths,
artifact mount and old training Compose jobs are removed; ML's sklearn training
extra is removed. No new service, port or RAG dependency was added.

Weights remain local. Export them before expecting neural ranking; check
`/ready.reranker.available`, mode and policy separately from index readiness.
Active inference waits at most two seconds for its lock, then discloses `busy`
fallback. Load/inference errors preserve retrieval with explicit status.
API/frontend deploy together on contract v0.7.0. The Nginx image pins the fixed
libexpat 2.9.0-r0 package and resumes UID 101 after installation.

See [setup/rollback](../../services/rag_api/README.md#candidate-reranker) and
[local validation](../milestones/ms2/reranker-active.md). Another-machine setup
and your runtime acceptance remain separate work.

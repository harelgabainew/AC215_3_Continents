# MS2 presentation outline and speaker notes

> **Historical presentation source — October 19, 2026.** Embedded Chroma, the then-missing shared DVC remote and remaining-work statements below describe that assembly date. The [current architecture](../../../architecture/current-technical-architecture.md) records later changes. These notes and their dated evidence are preserved; they are not a current runtime guide or a confirmed final presentation record.

Assembled October 19, 2026. Slides 1-11: approximately 12-13 minutes including a short demo. Slides 12-13 are appendices. Refresh the remaining-work slide after Martin finishes; the deck does not claim that work is already complete.

## 1. The Antagonist

AC215 / Milestone 2

Pam / Martin / Harel

Implementation and evidence: October 19, 2026

**Speaker notes:** 45 seconds. Describe the purpose: make a quantitative claim inspectable against official economic observations. The project combines neural retrieval/ranking with deterministic interpretation and arithmetic. We did not build a general fact-checker. Sources: README.md; docs/architecture/current-technical-architecture.md.

## 2. Working single-claim interface

A live claim reaches the backend and official FRED observations.

The review shows the verdict, source values and calculation.

Discussion and screenshot modes remain demos.

**Speaker notes:** 60 seconds. Point to the Live single claim label and observation row. This screenshot is an actual unmocked browser run on October 19, not a test fixture. The UI also has an evidence map. Perspectives synthesis is not connected. Source: docs/milestones/ms2/evidence/harel-2026-10-19/README.md and frontend-result.png.

## 3. Container pipeline

ingest -> rag_api -> api -> web

Ingestion completes before RAG starts; RAG readiness gates API startup.

Chroma is embedded in RAG and persists in a named Docker volume.

docker compose up --build -d

**Speaker notes:** 75 seconds. Open compose.yaml. Explain ingest is a finite job and Exited (0) is success. rag_api serves metadata and runs MiniLM. api handles interpretation and official observation verification. web serves static assets through Nginx and proxies /api. API container health is liveness; its /ready performs a deeper dependency check. Dependency ordering does not replace error handling after startup. The database is embedded, not a separate Chroma server container. Sources: compose.yaml; services/rag_api/ingest.py; services/api/src/antagonist_api/main.py; apps/web/nginx.conf.

## 4. Metadata, chunks and persistent state

Pinned input: 1,000 FRED series metadata records.

Cleaning and sentence chunking produce 1,288 indexed documents.

A complete index is reused; partial ingestion resumes.

Numerical observations are fetched at analysis time, not stored in Chroma.

**Speaker notes:** 75 seconds. Describe raw metadata versus cleaned text and embeddings, not a downloaded observation history. configs/fred_catalog.json is the pinned input. Cleaning removes formatting/noise; chunking preserves series context. The collection identity includes catalog, document policy and encoder revision. No silent metadata refresh occurs at startup. An empty volume gets initialized by ingest. A controlled with/without-chunking quality comparison is still pending Martin's work; integration tests do not prove chunking improves retrieval. Sources: services/rag_api/cleaning.py; chunking.py; ingest.py; configs/chunking_policy.yaml; docs/milestones/ms2/chunked-retrieval-integration.md.

## 5. Cross-encoder candidate ranking

EmbeddingGemma retrieves candidates; MiniLM reranks up to five.

Fine-tuning: 1,430 queries x five pairs = 7,150 training pairs.

Three epochs / batch 16 / learning rate 0.00002.

Exact-ID and reviewed-alias priorities remain protected.

**Speaker notes:** 75 seconds. MiniLM reads query and candidate metadata together, predicting relevance. One positive and four hard negatives per query; weighted binary cross-entropy with positive weight four. Base: cross-encoder/ms-marco-MiniLM-L6-v2. Our project fine-tunes existing weights, rather than training a language model from scratch. Runtime runs on CPU and never learns during requests. Relevance does not mean truth; reranking cannot recover an absent candidate. Source: experiments/harel/semantic-grounding-2026-10/TRAINING.md; retrieval.py; services/rag_api/reranker.py; ranking_policy.py. Upstream: https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2

## 6. Claim, series and calculation

U.S. unemployment increased from May 2024 to June 2024.

UNRATE / monthly / seasonally adjusted / percent

May: 3.9%     June: 4.1%

4.1 - 3.9 = +0.2 percentage points: SUPPORTED

**Speaker notes:** 90 seconds including live demo. Use the complete original claim from the saved example: The U.S. unemployment rate increased from May 2024 to June 2024. Identify the reviewed metric match and UNRATE#0 metadata document. Resolve exact dates May 1 and June 1. Explain values are monthly period labels, not daily unemployment measurements. The numerical result uses returned FRED values and cites both observation IDs. Acquired October 19, 2026; response realtime period October 15, 2026. Do not call these original-release values or a general claim of historical vintage truth. Raw request/response plus separate retrieval response and logs are saved. Source: docs/milestones/ms2/evidence/harel-2026-10-19/example-response.json.

## 7. Ranking gains and limitations

Challenge cases: 31/72 -> 45/72 correct at rank one.

Golden ranking subset: 64/131 -> 72/131.

Official excerpts: 8/21 -> 7/21.

Reused evaluations show gains and regressions; not universal improvement.

**Speaker notes:** 60 seconds. These compare first-ranked series on recorded candidate sets. Golden ranking subset is not the full 174-claim verdict benchmark. Reranking preserves Recall@5 because it only reorders the existing five candidates. Policy also guards explicit real versus nominal dollar wording. Official prose regressed slightly, so we do not claim the model always helps or that ranking gains directly equal verdict gains. Source: docs/milestones/ms2/reranker-active.md#ranking-recheck.

## 8. Reproducible environments and credentials

Python: uv.lock + uv sync --locked; frontend: npm ci.

Docker builds install dependencies; Compose injects the FRED key at runtime.

Only the analysis API receives FRED_API_KEY.

Selected weights restore from a checksum-verified private release.

**Speaker notes:** 75 seconds. Open services/rag_api/Dockerfile: dependency files are copied before source so source-only changes can reuse the installed dependency layer. uv sync --locked rejects incompatible lock state rather than silently resolving new versions. The API Dockerfile also copies its local package inputs before sync. Explain separate Python environments avoid mixing runtime/training requirements. .env is excluded by Git and Docker ignore rules; it is not copied into images. .env.example contains variable names without values. GitHub authentication for release download stays on host. No LLM API key is required. Source: infra/runbooks/credentials.md; .env.example; .dockerignore; compose.yaml; service Dockerfiles.

## 9. Recorded end-to-end validation

163/174 exact label matches / 93.68% / zero request errors.

145 correct decided verdicts + 18 correct numerical abstentions.

11 outside-catalog cases still request clarification.

Development regression on reused team claims; not held-out accuracy.

**Speaker notes:** 75 seconds. This is the October 18 full live run through Nginx, API, real RAG/MiniLM and FRED. It is not a new full evaluation on October 19. Do not attribute 93.68% to MiniLM alone. The grounding grammar, observation handling and verifier improved together. The integration report also records 3,422 API tests, 68 frontend Node checks and 16 desktop/mobile browser checks. Offline tests mock external transport; live evidence separately demonstrates provider integration. Sources: golden_dataset/integration-report-2026-10-18.md; results/integrated-live-2026-10-18.json; tests/README.md.

## 10. Local runtime evidence



**Speaker notes:** 45 seconds. This screenshot is browser-rendered actual docker compose ps output, not Docker Desktop UI. Point to three healthy services and completed ingestion. The raw instances.txt and structured instances.json accompany it, plus actual HTTP readiness screenshot. This is an existing local stack, not a final clean-checkout rehearsal. Source: docs/milestones/ms2/evidence/harel-2026-10-19/instances.json and instances.txt.

## 11. Remaining milestone acceptance

Martin: accessible DVC snapshot and tested restoration.

Martin: controlled chunking versus whole-document comparison.

Team: final startup/reuse rehearsal and presentation practice.

Submission: milestone2 branch and full commit hash on Canvas.

**Speaker notes:** 60 seconds. Status as assembled October 19: DVC pointer exists but no committed remote configuration; no shared restoration evidence. Do not present this slide as completed until the remaining work lands. Distinguish Chroma metadata backup from historical observation snapshots. README deliverables links and credential guide now exist; the team must rehearse this material without AI assistance. General product work such as agents, discussion extraction and screenshot understanding is deferred. TA dates: submit October 20 at 10 PM ET, evaluation October 22 at 9 AM ET. Sources: pasted Javier message; .dvc/config; data/index-backup.dvc; infra/runbooks/restore.md.

## 12. Appendix / repository walkthrough

compose.yaml + service Dockerfiles: execution and environments.

services/rag_api/: ingestion, chunking, search and model inference.

ml/: grounding and dates; services/api/: orchestration and verification.

apps/web/ + packages/contracts/: interface and shared typed responses.

**Speaker notes:** Appendix; not part of timed presentation. Be able to open and explain one function in each boundary. A model score never becomes a verdict directly. Runtime imports no experiments. Shared backend tests live at tests/, while golden_dataset/ contains claims, checks and evaluation evidence. Training is an isolated project under experiments/harel/semantic-grounding-2026-10. Explain what is generated locally, versioned in Git, or restored separately. Source: README.md; ml/README.md; services/api/README.md.

## 13. Appendix / live demonstration

docker compose ps -a

Open http://127.0.0.1:5175 / Single claim.

Analyze the unemployment example; inspect observations and evidence map.

If external data fails, show the dated saved response as recorded evidence.

**Speaker notes:** Appendix; demonstration plan. Do not show .env, expanded docker compose config, or raw container environments. Check /ready beforehand and confirm active reranker availability. Submit the exact saved example. Explain the two period labels, percent levels and percentage-point subtraction. Recorded artifacts are a fallback for presentation, not an API runtime fallback. Each teammate should practice the demo and answer compose, uv, data provenance and model-versus-rules questions independently. Source: docs/milestones/ms2/evidence/harel-2026-10-19/README.md; infra/runbooks/credentials.md.


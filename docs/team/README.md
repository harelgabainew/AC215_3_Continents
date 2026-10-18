# The Antagonist — MS2 Team Map

**Current environment setup:** use the [component uv projects and training job](../engineering/environment-setup.md#python-environment-boundaries-and-training).
The root `pyproject.toml` placeholder is removed; historical root-environment
assignments below no longer refer to an installable project. Sprint ownership
and Pam coverage are recorded in the [completion plan](../milestones/ms2/completion-plan-2026-10-18.md).

This repository runs for the whole project, across every milestone. It already holds placeholders for future milestones, so it is much larger than what anyone needs to touch for MS2.

- **For MS2, focus only on files marked `TODO — Milestone 2`.**
- **Ignore files marked `TODO — Future milestone`** during MS2 unless the team explicitly decides otherwise.
- Don't treat the full repository tree as the mental model of the project. For MS2 the project is a few active areas, connected by one pipeline.

Per-person workstream notes are in `HAREL.md`, `MARTIN.md`, and `PAM.md` in this folder.

---

## 1. The simple MS2 ownership map

```text
Harel  → frontend + model + project/GitHub coordination
Martin → data + FRED + RAG + Chroma
Pam    → environments + Docker + reproducibility
Shared → contracts + tests + integration understanding
```

### Harel

Active areas:

```text
apps/web/
ml/
experiments/harel/
packages/contracts/    ← shared, Harel coordinates
docs/                  ← project coordination
```

Responsibilities:

- frontend/UI implementation
- model training and evaluation
- synthetic claim-data work
- real-claim evaluation work
- model inference interface
- GitHub/project coordination
- coordinating shared contracts with team review

`ml/pyproject.toml` has **split responsibility**. Harel chooses the ML dependencies; Pam handles packaging, locking, and reproducibility.

### Martin

Confirmed active areas:

```text
services/rag_api/
data/
experiments/martin/
packages/contracts/    ← shared
```

Responsibilities:

- FRED metadata ingestion (no observation download — D14)
- FRED catalog
- normalization
- analysis-time FRED observation client
- metadata documents
- embeddings
- Chroma
- Top-K retrieval
- MS2 rule-based compatibility reranking

> **⚠ D01 is still awaiting Martin's confirmation.**
>
> ```text
> D01 is still awaiting Martin's confirmation.
> Proposed: Martin leads API orchestration and deterministic verification.
> Fallback: if Martin's workload is too high, Harel takes the verifier responsibility.
> ```
>
> Until D01 is confirmed, `services/api/` is:
>
> ```text
> Ownership pending D01 team confirmation.
> ```

### Pam

Active areas:

```text
infra/
compose.yaml
Makefile
.env.example
root pyproject.toml

apps/web/Dockerfile
services/api/Dockerfile
ml/Dockerfile

component pyproject.toml files
experiments/pam/
```

Responsibilities:

- shared development environment
- Python virtual environments
- dependency locking
- packaging
- Docker images
- Docker Compose
- service networking
- environment variables
- volumes
- Chroma persistence
- reproducible startup
- runbooks/troubleshooting

The **documented MS2 entry point** is:

```bash
make run
```

It is expected to wrap:

```bash
docker compose up --build
```

These are not competing commands: `make run` is the documented interface, and Compose does the work underneath it.

---

## 2. Shared contracts

```text
packages/contracts/
```

This folder is the shared boundary between components. If an object belongs in the shared contract package, nobody creates a duplicate request, response, or domain schema for it inside their own service. Services import or re-export the shared definitions.

The contract objects use the **SRS names**:

```text
AnalyzeRequest
SeriesCandidate
ClaimSpec
Observation
Calculation
ClaimResult
AnalysisResponse
SnapshotManifest
```

There is no contract object called `VerificationResult`. The file `verification_result.py` is only the placeholder that will hold the SRS concepts `Calculation` and `ClaimResult`.

The shared-contract principle:

```text
Martin promises what retrieval returns.
Harel promises what the grounding model accepts/returns.
The API promises what the frontend receives.
Pam packages the components without changing those boundaries.
```

---

## 3. The one MS2 pipeline everyone must understand

```text
User economic claim
        ↓
Frontend
        ↓
API
        ↓
Chroma retrieval
        ↓
Top-K FRED series candidates
        ↓
Claim Grounding Model
  - select/ground series
  - identify time range
  - identify operator
  - identify quantity if present
        ↓
Exact FRED observation lookup (fetched from FRED at analysis time, not stored — D14)
        ↓
Deterministic verification
        ↓
SUPPORTED / REFUTED / INSUFFICIENT
        ↓
Source + values + calculation + labelled score
        ↓
Frontend result
```

Notes:

- This follows the D10 ordering: `retrieve Top-K → grounding model → exact lookup → verifier → frontend`.
- The MS2 output is **not** a calibrated "confidence %". REQ-ML-009 requires calibration before anything is presented as confidence.
- If a score is shown in MS2, label it clearly as a retrieval or model score.

---

## 4. Who touches what

| Area | Primary | Reviewer / Shared |
|---|---|---|
| `apps/web/` | Harel | team |
| `ml/` | Harel | team |
| `services/rag_api/` (incl. its Dockerfile) | Martin | Harel, Pam |
| `services/api/` | Pending D01 | team |
| Dockerfiles / `infra/` / `compose.yaml` / `Makefile` | Pam | team |
| root `pyproject.toml` | Pam | team |
| `ml/pyproject.toml` dependencies | Harel | Pam packages/locks |
| `packages/contracts/` | Harel coordinates | all review |
| `tests/` | shared | all |
| `docs/PROJECT_TRACKER.md` | shared operational record | all |

---

## 5. What to ignore during MS2

These exist only to keep the long-term architecture visible:

```text
services/agents/
services/api/.../discussion/
services/api/.../multimodal/
future backend capabilities for discussion and perspectives
docs/milestones/ms3/
docs/milestones/ms4/
docs/milestones/ms5/
```

The canonical frontend now contains the review workspace, evidence map and Perspectives navigation in `apps/web/features/`. Discussion and screenshot modes remain browser demos; live extraction, generated arguments and synthesis need backend implementation. See [D20](../decisions/D20-canonical-frontend.md). Census, USAspending, BLS, and BEA connectors remain future placeholders.

**FRED is the only production evidence source for MS2.**

Don't delete these folders, and don't implement them during MS2.

---

## 6. How each teammate can see only active MS2 files

Harel:

```bash
grep -rl "TODO — Milestone 2" apps/web ml packages/contracts
```

Martin:

```bash
grep -rl "TODO — Milestone 2" services/rag_api services/api packages/contracts
```

Pam:

```bash
grep -rl "TODO — Milestone 2" infra apps/web/Dockerfile services/api/Dockerfile ml/Dockerfile .
```

Pam's command also searches the whole repository root, so it lists files outside her ownership. When the two disagree, the ownership map above decides.

---

## 7. Experiments rule

```text
experiments/harel/
experiments/martin/
experiments/pam/
```

These are personal sandboxes. The rule:

> Production code must never import from `experiments/`.

Once experimental work succeeds, clean it up and move it into the appropriate production component, with review and tests.

---

## 8. Shared understanding rule

Every teammate must eventually understand:

- where FRED data comes from
- how Chroma retrieval works
- what the grounding model does
- what deterministic verification does
- how the API connects components
- how containers start and communicate
- how the frontend receives results
- what currently fails
- what remains future work

Primary ownership means **implementation responsibility**, not exclusive knowledge.

---

## 9. Decision status

There are currently **7 decision records**. Counting the index README, `docs/decisions/` contains **8 files**.

```text
D01 — API/verifier ownership
D08 — antagonist_* package naming
D10 — MS2 pipeline order
D11 — React + TypeScript + Vite
D12 — FRED-only MS2 evidence source
D13 — rule-based MS2 reranking
D14 — metadata-only ingestion; observations fetched from FRED at analysis time (Martin)
```

> D01–D13 were accepted by Harel and D14 by Martin, but they still require team confirmation where the decision record says so.

None of them is closed automatically. Check each record's status line in `docs/decisions/`.

---

## 10. Current MS2 mental model

```text
Harel
  frontend + model

Martin
  FRED + RAG + Chroma

Pam
  environments + Docker + reproducibility

Shared
  contracts + tests + understanding
```

```text
Claim
→ Chroma
→ FRED candidates
→ grounding model
→ FRED observations
→ deterministic calculation
→ verdict
→ UI
```

This map covers the **MS2 implementation slice** only. The Antagonist's long-term architecture, described in the SRS and Project Guide, is much larger.

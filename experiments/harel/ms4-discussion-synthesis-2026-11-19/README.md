# Experimental discussion cases and final reports

This extends the preserved [verification handoff](../ms4-discussion-verification-2026-11-19/README.md).
User-approved scope: build complete discussion records, supporting/opposing roles,
final reports and evaluation for three synthetic discussion examples. All code and
evidence stay here; the requested [progress table](../ms4-discussion-verification-2026-11-19/STATUS.md)
is the sole intentionally updated file outside this new experiment.

**Completed experimentally; not ready for production integration.** All three
draft reports were generated, with nine structurally valid role outputs and
passed evidence audits. Semantic review found problems in every assembled
report. Start with [the three review copies](REVIEW.md), then read
[the measured findings](FINDINGS.md) and [semantic review](SEMANTIC_REVIEW.md).
The final offline suite has [146 passing tests](offline-tests-final-v3.json).
User review is pending; structural success is not semantic approval.

The original [plan](PLAN.md), input freeze and initial
[execution protocol](EXECUTION_PROTOCOL.md) remain historical planning/protocol
evidence. This README describes the current working path. Read the
[model-trial decision](MODEL_DECISION.md), [v2 refinement](REFINEMENT.md) and
[v3 contract decision](CONTRACT_V3_DECISION.md) for preserved failures and the
current contract v3, prompt v4 and measured-context transport.
Those revisions do not retroactively accept earlier outputs. Real outputs and
measurements are separate from the illustrative chat reports. Assistant review
and actual user approval are recorded separately.

## Pipeline

```mermaid
flowchart TD
    A[Supplied original post and every comment] --> B[Jev V3b classification and source spans]
    B --> C[Existing API per selected source: RAG, grounding and eligible FRED checks]
    B --> D[Complete discussion record: every source retained]
    C --> D
    D --> E[Supporting role: strengths and weaknesses]
    D --> F[Opposing role: strengths and weaknesses]
    D --> G[Arbiter: original target, all positions and evidence]
    E --> H[Independent output validation]
    F --> H
    H --> G
    G --> I[Validation, generated report and semantic review]
```

The two cases receive the same evidence view. Every role must account for all
sources, including opinions, anecdotes, reactions, failed premises and unresolved
claims. The full main post remains the target; a verified numerical subclaim
cannot replace a broader recovery or policy conclusion. The record separates
source positions and factual checks; review found that the current generated
prose still sometimes conflates them with reasoning strength.

The agents are separate role-specific calls to one installed local instruction
model. The current default is `qwen2.5:14b-instruct-q4_K_M`; each attempt records
the installed model digest. They have no new retrieval tools, private facts or autonomous debate loop.
Jev remains the hosted structured extractor; it is not the free-form generator.
The local generator cannot change completed numerical records. Optional ERE is
still only frozen in-sample statistical context and is never forced onto a case.

## Inputs and reproducibility

`inputs-v2/cases.json` is the active immutable input. It preserves the three chat
discussions, correcting only an emoji corrupted during the first PowerShell
materialization. The parent `cases.json` and its original manifest are unchanged.
Missing dates and subject references remain missing; no expected answer is added
to the inference payload. Evaluation-only criteria stay outside provider inputs.

Offline checks, from the repository root:

```powershell
services/api/.venv/Scripts/python.exe -m unittest discover -s experiments/harel/ms4-discussion-synthesis-2026-11-19 -p 'test_*.py' -q
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-synthesis-2026-11-19/run_evidence.py
```

Real evidence run using the configured local Compose API at port 8002, hosted
Jev and live FRED when eligible:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-synthesis-2026-11-19/run_evidence.py --live --output experiments/harel/ms4-discussion-synthesis-2026-11-19/results/evidence-NEW
```

Then generate the three roles from those frozen records using a running local
Ollama server at 127.0.0.1:11434 and the already installed model:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-synthesis-2026-11-19/run_synthesis.py --live --repair-once --evidence experiments/harel/ms4-discussion-synthesis-2026-11-19/results/evidence-NEW --output experiments/harel/ms4-discussion-synthesis-2026-11-19/results/reports-NEW
```

Paths must be new and inside this experiment. No default live provider calls,
automatic provider retries or automatic model downloads. `--repair-once` permits
one explicitly recorded structural-validation repair per role, preserving its
first rejected output. Expected answers are never repair feedback. Generation
errors leave the original discussion and completed factual results available.

The current transport uses a bounded schema for provider decoding and full
application validation afterward. Large string-length bounds are enforced by the
application because this Ollama/llama grammar implementation rejects their
expansion. Each role attempt first makes a **one-output-token context measurement**
using the exact messages, schema and model in a window justified by a conservative
UTF-8-byte bound. It then chooses the smallest permitted context accommodating
the measured prompt, report-output cap and reserve. The full response must report
the same prompt-token count. Both calls, model-digest checks, timings and token
usage are retained. The measurement token is not a generated report. The current
runner caps each full report at 1,800 output tokens; reaching a truncation limit
still fails. Duplicate JSON keys are rejected before they can overwrite a source
entry. Every raw provider response is retained.

For three discussions and three roles, there are at most nine initial report
attempts, or eighteen with `--repair-once`. Each attempt can make a measurement
call and a full-generation call, so provider-call counts may reach eighteen or
thirty-six respectively; early rejection produces fewer calls. Evidence collection
has its own ceilings of 45 classifier calls and 15 existing API requests. These
are configured limits, not claims that every attempt or factual check succeeds.

After a report run has completed and written its immutable evidence manifest,
replay its saved prompts, responses, validation decisions, context measurements
and rendered reports without calling any provider:

```powershell
services/api/.venv/Scripts/python.exe experiments/harel/ms4-discussion-synthesis-2026-11-19/evaluate_synthesis.py --run results/reports-NEW --evidence results/evidence-NEW --output audit-reports-NEW.json
```

This evaluator resolves those short paths inside the synthesis experiment. Use
a new audit filename outside either frozen run directory. An integrity pass is
separate from assessing whether the generated reasoning is correct and fair.

## Validation and limitations

The current **discussion-report-v3** contract fixes target/record identity and
requires a contribution object keyed by every original source ID. Each entry
contains a generated summary and assessment. Author, stance and factual-status
rows come directly from the immutable record; the model cannot supply replacement
metadata. Each narrative selects exact citation IDs from a record-derived registry.
Contribution entries may cite only their own source or mentions; global analysis
may cite across sources. Ownership comes from explicit registry mappings, never
from splitting or guessing an ID string. Literal numerical provenance and the ban
on generated URLs remain enforced. Missing, unknown or duplicate source keys fail.
The renderer uses original source order and preserves raw generated JSON.
These checks do not prove semantic
accuracy, fair representation, justified causal reasoning or that a copied number
is being used correctly. Assistant semantic review and actual user review are
recorded separately. A reaction without an extracted claim still needs a row.

The interrupted `results/reports-04` trial preserves three completed model outputs,
all rejected for reference ownership under its frozen v2 contract. Its 79 evidence
files plus manifest remain unchanged. The v3/prompt-v4 trial completed in
`results/reports-05`: all nine roles passed structure on their first attempts.
All three assembled reports need semantic revision. Historical outputs retain
their original validation decisions.

The current renderer now lists every relationship independently of claim binding,
with source-scoped link IDs. The frozen original reports are unchanged; review
copies prepend the complete relationship table and assistant notes. The final
audit replays the original frozen renderer. The task-created Ollama server was
stopped after completion; start a local server before another live generation run.

The local evidence run is not a cloud deployment or production discussion route.
Only one numerical check was resolved in the first three-case run, despite all
13 source-level API requests succeeding operationally. Missing dates, generic
metric grounding and extraction-boundary differences remain visible. In particular,
the generic price-rise comment is unresolved in the actual record; the mock chat
report's assumed refutation must not be inserted into a generated report.
This is three-case development evidence, not independent held-out accuracy.

## Files

| File | Purpose |
|---|---|
| [REVIEW.md](REVIEW.md), [FINDINGS.md](FINDINGS.md) | Three review copies, actual results, limitations and next decision |
| [SEMANTIC_REVIEW.md](SEMANTIC_REVIEW.md), [semantic-review.json](semantic-review.json) | All-role assistant review with exact issue locations; user review pending |
| [final generation audit](audit-reports-05-final.json), [final test receipt](offline-tests-final-v3.json) | Immutable replay and 146 offline test results |
| [record_builder.py](record_builder.py), [run_evidence.py](run_evidence.py) | Complete records and bounded real evidence runner |
| [legacy_loader.py](legacy_loader.py) | Reuse prior experimental code without module-global collisions |
| [output_contract.py](output_contract.py) | Strict generated-output and citation/status validation |
| [generation.py](generation.py) | Bounded local generation transport and capability probe |
| [report_prompts.py](report_prompts.py) | Three roles, common evidence view and exact source ledger |
| [run_synthesis.py](run_synthesis.py) | Real role calls, saved failures, validation repair and Markdown rendering |
| [evaluate_synthesis.py](evaluate_synthesis.py) | Offline replay using each run's frozen prompts, contracts and renderer |
| [audit_evidence.py](audit_evidence.py), [evidence audit](audit-evidence-01.json) | Independent extraction/API/record and arithmetic replay |
| [test_record.py](test_record.py), [test_output_contract.py](test_output_contract.py), [test_generation.py](test_generation.py) | Offline record, output and transport failure-boundary tests |
| [MODEL_DECISION.md](MODEL_DECISION.md), [REFINEMENT.md](REFINEMENT.md), [CONTRACT_V3_DECISION.md](CONTRACT_V3_DECISION.md) | Preserved model-trial history and explicit contract revisions |

No production module imports this folder. Earlier experiment results and audit
receipts are preserved; improvements require new evidence rather than editing
old outcomes to match the desired story.

# Experimental discussion cases and final reports

This extends the preserved [verification handoff](../ms4-discussion-verification-2026-11-19/README.md).
User-approved scope: build complete discussion records, supporting/opposing roles,
final reports and evaluation for three synthetic discussion examples. All code and
evidence stay here; the requested [progress table](../ms4-discussion-verification-2026-11-19/STATUS.md)
is the sole intentionally updated file outside this new experiment.

The original [plan](PLAN.md) and input freeze remain historical planning evidence.
The [execution protocol](EXECUTION_PROTOCOL.md) describes the actual implementation
and validation boundaries. Real outputs and measurements are separate from the
illustrative chat reports. See the final findings and review when available.

## Pipeline

```mermaid
flowchart TD
    A[Supplied original post and every comment] --> B[Jev V3b classification and source spans]
    B --> C[Existing API per eligible source: RAG, reranking, grounding, FRED]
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
cannot replace a broader recovery or policy conclusion. Source positions,
factual checks and reasoning strength remain distinct.

The agents are separate role-specific calls to one installed local instruction
model. They have no new retrieval tools, private facts or autonomous debate loop.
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

The transport uses a bounded schema for provider decoding and full application
validation afterward. Large string-length bounds are enforced by the application
because this Ollama/llama grammar implementation rejects their expansion. Context
preflight uses a conservative UTF-8-byte upper bound plus schema, output and
template reserve; oversized prompts are rejected instead of silently shortened.

## Validation and limitations

The output contract checks exact target/record identity, ordered source coverage,
ownership, source-scoped references, authoritative factual statuses, literal
numerical provenance and no generated URLs. These checks do not prove semantic
accuracy, fair representation, justified causal reasoning or that a copied number
is being used correctly. Assistant semantic review and actual user review are
recorded separately. A reaction without an extracted claim still needs a row.

The local evidence run is not a cloud deployment or production discussion route.
Only one numerical check was resolved in the first three-case run; missing dates,
generic metric grounding and extraction-boundary differences remain visible.
This is three-case development evidence, not independent held-out accuracy.

## Files

| File | Purpose |
|---|---|
| [record_builder.py](record_builder.py), [run_evidence.py](run_evidence.py) | Complete records and bounded real evidence runner |
| [legacy_loader.py](legacy_loader.py) | Reuse prior experimental code without module-global collisions |
| [output_contract.py](output_contract.py) | Strict generated-output and citation/status validation |
| [generation.py](generation.py) | Bounded local generation transport and capability probe |
| [report_prompts.py](report_prompts.py) | Three roles, common evidence view and exact source ledger |
| [run_synthesis.py](run_synthesis.py) | Real role calls, saved failures, validation repair and Markdown rendering |
| [audit_evidence.py](audit_evidence.py), [evidence audit](audit-evidence-01.json) | Independent extraction/API/record and arithmetic replay |
| [test_record.py](test_record.py), [test_output_contract.py](test_output_contract.py), [test_generation.py](test_generation.py) | Offline record, output and transport failure-boundary tests |

No production module imports this folder. Earlier experiment results and audit
receipts are preserved; improvements require new evidence rather than editing
old outcomes to match the desired story.

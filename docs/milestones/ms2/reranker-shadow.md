# Series reranker: shadow integration, October 17, 2026

**Historical model record:** [October 18 active integration](reranker-active.md) retires the selector/verdict models and enables guarded MiniLM ordering. Old training commands require the [baseline checkout](../../research/retired-models.md). Recorded results below are preserved unchanged.

**Implemented and validated locally:** A's trained cross-encoder now runs inside
the existing RAG service, in optional shadow mode. It logs an alternative ordering
of the existing candidates. The original search response, grounding decisions,
FRED observations, calculations and verdicts remain authoritative.

This completes the proposed shadow integration, not automatic reranker-based
series selection. `ClaimGrounder` still selects through IDs, reviewed aliases or
the existing bounded selector; candidate order alone does not expand coverage.
The model's weaker performance on official prose remains a reason to evaluate
further before giving it selection authority.

[D21](../../decisions/D21-shadow-series-reranker.md) records the decision and
review boundaries. [Martin's handoff](../../team/MARTIN.md#october-17-reranker-handoff-from-harel)
identifies the retrieval changes to review; [Pam's handoff](../../team/PAM.md#october-17-reranker-runtime-handoff)
covers runtime setup and remaining acceptance.

## Implementation and ownership

| Location | Role |
| --- | --- |
| `ml/src/antagonist_ml/training/export_reranker.py` | Export the frozen checkpoint; verify recorded weights and compatibility; publish the manifest last; refuse overwrites |
| `services/rag_api/reranker.py` | Verify every artifact file, load once on CPU, score at most five original documents, preserve rule priority and stable ties |
| `services/rag_api/api.py` | Initialize shadow mode, observe searches, expose availability/counters through `/ready` |
| `compose.yaml`, `.env.example` | Read-only artifact mount and `off`/`shadow` settings |
| RAG/API Docker test targets | Run reranker tests with the RAG dependencies; keep them out of the lighter API image |
| `tests/unit/test_reranker.py`, `test_rag_api.py` | Artifact compatibility, candidate/response preservation, malformed scores, errors, concurrency and readiness |
| `tests/ml/test_reranker_export.py` | Export integrity and immutability |
| `tests/integration/test_reranker_runtime.py`, `tests/fixtures/reranker_parity.json` | Actual CPU checkpoint parity and optional frozen evaluation |
| `scripts/smoke_reranker.py` | Real before/after HTTP comparison through RAG and the web proxy, plus concurrent requests |
| `scripts/prepare_reranker_evaluation.py` | Recreate the frozen candidate-document input from the saved experiment predictions |

No production module imports `experiments/`. The export command reads a supplied
experiment directory offline. No training runs during startup or requests, and
no new runtime dependency was added. No frontend or analysis-contract change is
needed for shadow mode. Chroma and its existing encoder/index are retained.

The artifact is `cross-encoder-16cd8f0835fdc919`, with weights SHA-256
`16cd8f0835fdc919b524a122e1f21f6a5a22aac4a68bcd8870e50b5defa31bd8`.
The manifest records all configuration/tokenizer hashes, original training
metadata, catalog fingerprint, embedding revision and document policy.
It uses maximum length 256 and the `preserve-rule-matches-v1` policy.
Explicit-ID/reviewed-alias matches retain priority in the proposed order;
remaining candidates beyond the first five retain their original order.
The original cosine distance is never overwritten with a cross-encoder score.

## Validation performed

| Check | Result |
| --- | --- |
| Baseline RAG suite before changes | 37 passed |
| Updated RAG offline suite | 61 passed; two actual-checkpoint tests intentionally skipped without an artifact |
| API, contracts, grounding and verifier suite | 3,260 passed |
| ML/export suite | Five passed |
| Actual checkpoint in Python 3.14 CPU container, networking disabled | Both opt-in tests passed; three frozen inference-parity cases and 224 evaluation examples |
| Actual RAG `/search`, before versus shadow | Six responses exactly unchanged, including explicit IDs, aliases, top-1/top-20 and raw semantic search |
| Actual web proxy → API → RAG/FRED → verifier | Ten responses unchanged except request/observation acquisition timestamps |
| Four concurrent clients, 12 searches | All results unchanged; seven busy shadow calls skipped; no scoring failures |

The live examples included supported/refuted claims, historical relative dates,
ambiguous wording, causal wording, and a missing New Year's Day observation.
Results retained seven numeric verdicts, two clarification responses, and one
`INSUFFICIENT_EVIDENCE` result. No response was replaced with a fixture.
The index remained at 1,000 series and 1,288 chunks. All three runtime services
were healthy after the change, and RAG reported `mode: shadow, available: true`.

The actual container used Python 3.14.8, PyTorch 2.13.0+cpu, Sentence Transformers
6.1.0 and Transformers 5.19.0. Its networking-disabled inference test establishes
that the exported model is self-contained; the service's original embedding
encoder retains its existing cache/download behavior.

### Remeasured rule-preserving ranking

The earlier experiment allowed all five candidates to move. The runtime's rule
priority was re-evaluated with real CPU inference on the same frozen candidate
documents. No ordering difference occurred in these 224 eligible examples.
Adversarial unit tests separately verify that a low-scoring reviewed alias stays
ahead of high-scoring semantic candidates.

| Frozen evaluation source | Rows | Original top-1 | Proposed top-1 | Recall@5, unchanged |
| --- | ---: | ---: | ---: | ---: |
| Separately agent-authored challenge | 72 | 43.1% | 62.5% | 79.2% |
| Team golden claims | 131 | 48.9% | 55.0% | 74.8% |
| Actual official excerpts, without surrounding context | 21 | 38.1% | 33.3% | 66.7% |

These are reused evaluation samples, not a new independent human benchmark.
Official excerpts come from four releases. The original training coverage-label,
shared-observation and single-seed limitations still apply; see the
[experiment report](../../../experiments/harel/semantic-grounding-2026-10/README.md).
These ranking gains do not measure better deployed verdict accuracy.

Median CPU scoring time was about 51–56 ms across those groups, excluding
retrieval. The small concurrent HTTP check measured median 374 ms, maximum
510 ms including embeddings and request handling. This is a local smoke/load
check, not a production capacity guarantee. Shadow scoring is synchronous and
adds latency when it runs; one nonblocking inference lock bounds concurrent
scoring, but does not impose a hard inference timeout.

## Operation, evidence and reproduction

Follow [export, enable, availability and rollback](../../../services/rag_api/README.md#candidate-reranker).
The local ignored `.env` enables shadow mode; the committed default stays `off`.
A missing/corrupt/incompatible optional checkpoint reports unavailability without
failing otherwise valid retrieval. Inference failures increment a counter and
preserve the ordinary result. An unsupported mode is a configuration error.

Structured `reranker_shadow` log events contain a query hash, candidate IDs,
proposed order, model version, scores and elapsed time. They omit raw claim text
and exception messages. Counters reset when the process restarts. Scores are
uncalibrated ranking logits, not confidence in a claim's truth.

[Sanitized recorded evidence](evidence/reranker-shadow-live.json) includes the
artifact manifest, test counts, frozen-policy metrics, live comparison summary
and three actual shadow events. Full before/after response snapshots and evaluation
inputs remain in ignored `artifacts/reranker-validation/`.

To repeat the live comparison, first set `RERANKER_MODE=off`, recreate RAG, and
wait for readiness. Use a new baseline filename:

```powershell
python scripts/smoke_reranker.py capture --baseline artifacts/reranker-validation/before-new.json
# Set RERANKER_MODE=shadow in root .env, then:
docker compose up -d --no-deps rag_api
# Wait until /ready.reranker.available is true, then:
python scripts/smoke_reranker.py verify --baseline artifacts/reranker-validation/before-new.json --output artifacts/reranker-validation/live-new.json
```

For actual checkpoint tests, build `rag-tests` and mount the exported checkpoint:

```powershell
docker compose --profile test build rag-tests
$rerankerArtifacts = (Resolve-Path artifacts).Path
docker run --rm --network none --mount "type=bind,source=$rerankerArtifacts,target=/models,readonly" -e RERANKER_TEST_MODEL_PATH=/models/series-reranker-v1 the-antagonist-rag-tests python -m pytest -q tests/integration/test_reranker_runtime.py
```

That runs the three parity cases and skips the larger evaluation unless supplied.
To repeat the 224-example evaluation after reproducing the original experiment:

```powershell
python scripts/prepare_reranker_evaluation.py --run experiments/harel/semantic-grounding-2026-10/runs/retrieval --output artifacts/reranker-validation/evaluation-input.json
$rerankerReports = (Resolve-Path artifacts/reranker-validation).Path
docker run --rm --network none --mount "type=bind,source=$rerankerArtifacts,target=/models,readonly" --mount "type=bind,source=$rerankerReports,target=/results" -e RERANKER_TEST_MODEL_PATH=/models/series-reranker-v1 -e RERANKER_EVALUATION_INPUT=/models/reranker-validation/evaluation-input.json -e RERANKER_EVALUATION_OUTPUT=/results/guarded-evaluation.json the-antagonist-rag-tests python -m pytest -q -s tests/integration/test_reranker_runtime.py
```

FRED can revise observations; a comparison made on different dates can detect
evidence changes unrelated to this integration. Do not silently ignore such a
difference. Automatic candidate selection, broader parser coverage and UI exposure
of reranker provenance remain separate future work.

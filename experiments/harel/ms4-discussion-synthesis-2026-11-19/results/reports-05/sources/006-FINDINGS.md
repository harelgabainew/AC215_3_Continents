# Three discussion reports: measured findings

Status: real extraction and verification completed; final generation and review
are in progress. This file records actual evidence, not the earlier illustrative
chat answers. Work remains experimental; the production discussion endpoint is
unchanged.

## What was built

The pipeline preserves the full main post and every comment in a complete
discussion record. Jev classifies the supplied participants' contributions;
eligible sources pass unchanged through the existing single-person API. Exact
source spans bind those checks back to their authors. Separate supporting and
opposing calls receive identical evidence. An arbiter receives both cases plus
the original complete record. The roles organize arguments; they do not invent
participants, obtain separate facts or override deterministic results.

The generator is the already installed local Qwen2.5 14B instruction model via
Ollama. Hosted Jev performs classification and extraction. The API runs locally
in the existing Compose setup, using real dependencies when eligible. This is
neither a cloud discussion deployment nor a trained new model.

## Actual evidence from the three original discussions

| Scenario | What the real engine established | What remains unresolved |
|---|---|---|
| SYNTH-001: popular but false unemployment claim | The dated main post is REFUTED: UNRATE fell from 13.2% in May 2020 to 11% in June 2020. The calculation was independently audited. | The opposing comment quotes the same numbers but omits dates, so its own check needs clarification. Agreement, personal difficulty and the emoji remain represented without becoming national statistical evidence. |
| SYNTH-002: improvement means the problem is solved | No numerical verdict was returned. The complete broader conclusion, objections, workplace anecdote and inflammatory agreement remain in the record. | Dates are missing. A participant's numerical assertion cannot be reported as a checked improvement, and even a checked decline would not by itself define or establish that the problem is solved. |
| SYNTH-003: employment versus price priorities | No numerical verdict was returned. Both policy preferences and the conditional position remain substantive contributions. | The generic prices claim is unresolved, not refuted. Two exact-span bindings failed because the extractors produced different boundaries or no claim. The policy priority cannot be settled as a numerical true/false choice. |

The saved [evidence audit](audit-evidence-01.json) verified 223 files, 45 source
snapshots, 41 classifier calls and 13 successful API calls. It accounts for all
15 sources and 16 extracted mentions: 14 exact-bound, two explicitly unmatched.
API executions include one numerical verification, six clarification outcomes
and seven skipped statements. There were no automatic provider retries.

Classifier usage was 98,281 reported tokens (86,047 input; 12,234 output). The
API responses report another 84 Jev model calls. Logs show eight retrieval
searches and seven active reranking events. These counts establish execution;
they do not establish retrieval accuracy or broad classification accuracy.

No ERE statistical result is forced onto these examples. Missing or incompatible
relationships remain visible. ERE is optional in-sample statistical context;
neither an opinion nor a disputed inference becomes established through it.

## What the generation trials taught us

| Preserved run | Observed result | Decision |
|---|---|---|
| capability-01 | Real small structured output retained source IDs and no-checked-facts uncertainty. | Capability established only; not a discussion-quality score. |
| reports-01 | Ollama's grammar expansion rejected large string-length repetition bounds. | Keep those bounds in application validation; remove only those string bounds from the provider grammar. |
| reports-02 | General 14B produced text but used a mention ID where a source ID was required. The run was interrupted after preserving the rejection. | Clarify source and mention identity in the prompt and schema. |
| reports-03 | The smaller model repeatedly failed source order and, more seriously, presented unresolved commenter numbers as verified data and mislabeled a descriptive target. | Reject these outputs; return to the general instruction model. No controlled accuracy comparison is claimed. |
| reports-04 | Three completed outputs failed source/mention reference consistency. The run was interrupted before bulk execution, with all raw attempts preserved. | Replace redundant generated identity fields with an explicit v3 contract. Unresolved-comment and status-language criticisms remain separate. |

Contract v2 required the exact complete set of unique source IDs; the renderer
restored their original order by ID. This did not prevent independently generated
source and mention reference lists from contradicting one another. The explicit
v3 correction uses one exact citation registry and contributions keyed by source.
Code renders stance and factual statuses directly from the immutable record;
the model writes narrative text and selects citations. This does not reinterpret
old rejected outputs or resolve semantic errors automatically. Actual numerical
result references are derived from the record; expected answers remain outside
inference.

A one-token context probe measures the exact same model/messages/schema before
full generation. The full call must retain the measured prompt token count and
the pinned model digest. This avoids unnecessary context allocation without
silently dropping evidence. Probe calls and tokens are accounted for separately;
a probe is never counted as a generated report.

## Evaluation boundaries

The offline tests check source coverage, ownership, exact whole-target identity,
status preservation, citation and numerical-literal provenance, immutable raw
attempts, context/model identity, bounded failures and explicit repairs. A
literal occurring in cited material does not prove it is being used correctly.
Schema success is therefore separate from semantic review of every role.

These are three authored development cases used for implementation and prompt
refinement. They are not a held-out test set or a basis for a general accuracy
claim. Assistant semantic review and user review are separate; user review is
pending. No production integration, training or deployment is authorized by a
passing experiment alone.

## Next decision after reviewing the reports

Review whether the final reports fairly capture the discussion, factual limits,
reasons and values. Then freeze a separate challenge set before further prompt
tuning. The first concrete upstream issue is safe reply-context resolution:
carry explicit parent context only with attribution and traceability, then test
that it never borrows dates or facts from another discussion. This is a proposed
next experiment, not implemented behavior.

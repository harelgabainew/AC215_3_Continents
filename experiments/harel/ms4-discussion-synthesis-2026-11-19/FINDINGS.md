# Three discussion reports: measured findings

Status: steps 2-5 were implemented and executed experimentally. All three real
draft reports exist; all nine role outputs passed structural validation on their
first attempt. **All three assembled reports need semantic revision before
integration.** Start with the [review copies](REVIEW.md) and
[assistant semantic review](SEMANTIC_REVIEW.md). User review remains pending.
The production discussion endpoint is unchanged.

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

| Authorized step | Completed work | Readiness |
|---|---|---|
| 2. Complete discussion records | Three discussions processed through real Jev/API calls retain every source, full target, check, uncertainty and relationship state. | Evidence audit passed; one numerical verdict, with other outcomes preserved honestly. |
| 3. Supporting/opposing roles | Separate real model calls use the same evidence and exact citation registry. Fixed metadata comes from code. | Implemented and exercised; prose still needs quality improvements. |
| 4. Three final-report drafts | Each arbiter received both actual cases and the complete underlying record. | Three generated drafts, with review warnings; no production integration. |
| 5. Test and review | Offline tests, immutable evidence replay, arithmetic audit, all-role semantic review and progress-table update. | Structural/integrity checks passed; semantic review found issues in every assembled report. |

## Completed generation run

The [final integrity audit](audit-reports-05-final.json) checks 176 generation
evidence files plus all 223 upstream evidence files. Both records and original
raw reports remain unchanged. It verifies 45 source entries across nine roles,
48 **record-derived** mention statuses and 147 generated narrative objects.
These are structural/provenance counts, not semantic-accuracy scores.

The run made nine full generations and nine separate one-token context probes:
18 provider calls, zero repairs, zero truncated reports. Full generations used
33,708 prompt tokens and 7,695 output tokens. Including probes, usage was 67,416
prompt tokens and 7,704 output tokens. Total run time was 1,571.992 seconds
(about 26.2 minutes) on this laptop. All full calls used 8,192-token contexts,
with measured and full-call prompt counts matching. These measurements exclude
earlier interrupted trials and are not a production performance benchmark.

[146 offline tests passed](offline-tests-final-v3.json), including a final
relationship-display regression. The earlier [145-test receipt](offline-tests-v3.json)
is preserved separately. The task-created idle local generator server was
stopped afterward; no model files were changed ([cleanup receipt](runtime-cleanup.json)).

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

No ERE statistical result was returned for these examples. Three recorded
relationships have unsupported factual-gate/ERE states; one has withheld context
after an exact-span binding mismatch. These are eligibility/binding outcomes,
not numerical ERE executions or findings that an argument is false. ERE remains
optional in-sample statistical context; neither an opinion nor a disputed
inference becomes established through it.

## What the generation trials taught us

| Preserved run | Observed result | Decision |
|---|---|---|
| capability-01 | Real small structured output retained source IDs and no-checked-facts uncertainty. | Capability established only; not a discussion-quality score. |
| reports-01 | Ollama's grammar expansion rejected large string-length repetition bounds. | Keep those bounds in application validation; remove only those string bounds from the provider grammar. |
| reports-02 | General 14B produced text but used a mention ID where a source ID was required. The run was interrupted after preserving the rejection. | Clarify source and mention identity in the prompt and schema. |
| reports-03 | The smaller model repeatedly failed source order and, more seriously, presented unresolved commenter numbers as verified data and mislabeled a descriptive target. | Reject these outputs; return to the general instruction model. No controlled accuracy comparison is claimed. |
| reports-04 | Three completed outputs failed source/mention reference consistency. The run was interrupted before bulk execution, with all raw attempts preserved. | Replace redundant generated identity fields with an explicit v3 contract. Unresolved-comment and status-language criticisms remain separate. |
| reports-05 | All nine roles generated and passed structure on their first attempts; three assembled reports produced. | Integrity passed; all three drafts need semantic revision. Preserve them as measured development evidence. |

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

| Report | What worked | Main review findings |
|---|---|---|
| SYNTH-001 | Correct dated main-claim refutation; every contribution retained. | An unresolved opposing comment is called correct; the arbiter repeats that mistake. The opposing case misattributes anecdotal support, and a reaction is assigned an unresolved claim in prose. |
| SYNTH-002 | Full improvement-versus-solved target remains mixed; missing numerical verification is acknowledged; the insult is retained. | Some passages turn reported declines/layoffs into facts, overstate what a local anecdote establishes, or blur a participant's expressed stance with the strength of their reasoning. |
| SYNTH-003 | Both policy sides and the conditional reply remain in the source table; no fabricated numerical verdict or forced winner. | Supporting role and arbiter label the normative target mixed, treat preferences as deficient for lacking numerical proof, and underuse the conditional severity argument. Some clarification language inaccurately suggests the explicit dates are unclear. |

The first completed v3 discussion illustrates why structural and semantic checks
are separate. Its supporting, opposing and arbiter outputs all passed structural
validation on their first attempts. The main numerical refutation was correct.
However, the supporting case called the undated opposing comment correct, and
the arbiter repeated that sentence while the fixed status table still said
unresolved. The opposing case also misattributed anecdotal support to its side.
The assembled report therefore needs revision. These are observed failures in
this candidate, not an estimate of general model accuracy.

The arbiter receiving the original record did not by itself prevent error
propagation. A recorded fact, a participant's assertion and a generated
interpretation must remain distinguishable in prose as well as in status fields.

Review also found a deterministic display issue: the frozen renderer omitted a
withheld relationship with no bound mention IDs and printed repeated `L1` links
without their source IDs. The current renderer is fixed and regression-tested.
Review copies add a complete, source-scoped relationship table before the
**unchanged original report body**. The saved run is still replayed with its
original frozen renderer; no model output or historical report was rewritten.

The offline tests check source coverage, ownership, exact whole-target identity,
status preservation, citation and numerical-literal provenance, immutable raw
attempts, context/model identity, bounded failures and explicit repairs. A
literal occurring in cited material does not prove it is being used correctly.
Schema success is therefore separate from semantic review of every role.

These are three authored development cases, each with a post and four replies,
used for implementation and prompt refinement. The output contract is bounded
to this small discussion size. They are not a held-out test set or a basis for a general accuracy
claim. Assistant semantic review and user review are separate; user review is
pending. No production integration, training or deployment is authorized by a
passing experiment alone.

## Next decision after reviewing the reports

First review this report format and its known errors. The next experiment should
target faithful wording: distinguish a participant's assertion from a checked
fact, preserve who supports which point, treat normative preferences as values,
and qualify what local anecdotes establish. Keep the fixed factual ledger.

Separately, test safe reply-context resolution with explicit provenance, including
negative cases that prohibit borrowing dates or facts from another discussion.
Freeze a fresh challenge set before further tuning. The present results support
continuing this experiment, **not integrating the generator into production**.

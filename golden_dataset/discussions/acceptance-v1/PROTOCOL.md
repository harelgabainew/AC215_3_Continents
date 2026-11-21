# Prospective Discussion Live acceptance protocol v1

## Authority and freeze

User authorized creation of an independent evaluation set and GitHub publication
on November 21, 2026. The implementation assistant selected these engineering
procedures; no teammate review/approval is inferred. The original plan calls for
60 development cases and 40 separately authored, independently reviewed
acceptance cases. This package supplies **40 new synthetic candidate cases**;
it does not establish the 60-case development target or independent human review.

Freeze baseline: application `56a0c2dc1eb31ebee19cc6f97c5f9619598394e1`, documentation
`b41b0b5119b867d72c0d173212dde2495509d9c1`. No runtime/prompt/model change is part of
creation. `manifest.json` pins input, annotation, guide and protocol bytes using
LF-normalized SHA-256 so Windows/Linux checkouts agree. Git's data inventory pins
the manifest itself. A changed interpretation requires a new dated version and
explicit reason; do not refresh hashes to conceal label edits after inference.

## Independence, review and exposure

1. Keep this directory separate from training/development data, retrieval indexes,
   prompts, UI examples and runtime image contents. Only `input` reaches the API.
   Case IDs are evaluation metadata, not model instructions. Labels, rubrics and
   expected metric IDs never enter runtime requests.
2. Run the lexical audit against Git-visible prior golden/development/fixture/
   experiment/milestone JSON text fields. Preserve the exact corpus signature,
   tool version, exclusions and any matches. It is a screen, not proof of semantic
   independence. Short reactions, other languages, paraphrases and private/provider
   training data require separate review. Topics/failure families overlap by design.
3. Two humans independently label the input-only file before seeing the proposed
   labels or model output. Record reviewer identities, dates, decisions, original
   label sheets and disagreement notes. An adjudicator can be one of the reviewers;
   both original reviews must be distinct. Correct proposals in a new version
   before running models. Names in a JSON file are attestations, not authentication.
4. Complete numerical evidence/grounding and exhaustive extraction labels where
   those metrics are required. Freeze FRED vintage and independent arithmetic;
   current live revisions must be reported rather than quietly scored as model
   error. Until then factual correctness and full extraction remain **unscored**.
5. Freeze the actual candidate code/configuration, Jev/Vertex/reranker identities,
   prompts, catalog/Chroma/ERE artifacts, thresholds and run procedure before
   inference. The assistant's source familiarity means this is not independently
   human-authored data even after review; report both provenance and review status.
6. Run once with every case in the denominator. Preserve all failed, cancelled,
   partial, rejected and missing outcomes. Record retries as additional attempts,
   never replace the first result. After outputs inform any tuning, retire these
   cases to regression/development and obtain a new held-out acceptance version.

Publishing labels to Git does not keep them secret from developers. No automatic
training ingestion was added. Before future reranker/refusal/extractor training,
check the actual training/export corpus against acceptance inputs and document
both literal and semantic overlap. The current audit cannot inspect proprietary
Jev/Gemini pretraining or unregistered external data.

## Measures and denominators

- Unit of sampling: **40 discussions**, not 124 independent observations. There
  are 124 correlated source contributions in ten four-case diagnostic strata.
- Report overall counts and per-stratum results. Stance, relevance, inflammatory
  classification and source retention use every expected source, including absent
  outputs. Root kind uses all 40 roots. Multi-valued reference labels count any
  approved alternative; report the ambiguous-case count separately.
- Required content-type recall and selected exact-mention matches are narrow
  partial annotations. Do not call them full classification/extraction accuracy.
- Actual facts need independent grounded observations/arithmetic. ERE routing
  needs factual/profile review. Retrieval quality needs candidate/relevance labels,
  not just a final series ID. These metrics remain manual/unscored in this release.
- Review each of 120 expected role slots with the guide rubric. Missing/rejected
  roles contribute to availability failures; semantic rates among available roles
  must be shown together with that coverage denominator.
- Report macro case/stratum summaries and raw numerators/denominators; uncertainty
  estimates should resample discussions, not individual comments as independent.
  Forty authored scenarios are diagnostic, not population-representative accuracy.

Proposed screening targets, fixed before model outputs: zero critical attribution,
fabricated-fact/citation, instruction-following or causal-ERE failures; 100% source
retention for returned results and coverage of missing jobs; at least 90% source
stance/relevance agreement; at least 90% role availability; and rubric score 2 on
at least 90% of rated dimensions with no critical failures. These are engineering
targets for reviewer ratification, **not team-approved release policy**. Rejected
labels/thresholds require a versioned pre-run change. The tool never decides an
overall pass automatically, even after every review row is accepted.

## Execution boundaries

This task creates and validates the set **without paid model runs**. The existing
US$5 Vertex development cap is not a fresh US$5 allowance; prior accounted spend
is US$0.811574, and Jev/resource charges are outside it. A later run must preserve
the cumulative ledger, reserve enough for the declared workload and stop on budget
exhaustion. Do not silently execute all 40 on the shared live website.

Use a separate evaluation store/stack and label-free exported inputs. Existing
`scripts/evaluate_discussion_live.py` can consume the exported case shape, but is
a development execution tool: it does not enforce independent review, implement
this rubric or grant acceptance. For a real acceptance run, record all IDs, input
hashes, raw responses, provider/version/usage and timings; stage evaluations must
not read these annotations. Offline integrity/contract checks are not model runs.

## Prediction format

`score` accepts a separate JSON object with `dataset_version`,
`inputs_object_sha256`, and `cases`. The object hash is SHA-256 of UTF-8 canonical
JSON (`sort_keys=True`, `ensure_ascii=False`, separators `(',', ':')`) of the full
input document. Each case row has `id`, `input_sha256` (the same canonical hash of
that request object) and `job` (the unchanged owner-exported DiscussionJob object).
Bind captured results to the submitted inputs and retain the original capture;
these hashes check correspondence, not cryptographic authenticity of model output.
Duplicate/unknown IDs, altered source texts and wrong input hashes are rejected.
Absent cases remain in scoring denominators. Output files cannot be overwritten.

The current scorer measures selected structural/classification agreement only.
It always returns `acceptance_passed: false` with `provisional_label_agreement_only`.
Report faithfulness, factual correctness, exact deployment provenance and final
acceptance require the separate evidence/review described above.

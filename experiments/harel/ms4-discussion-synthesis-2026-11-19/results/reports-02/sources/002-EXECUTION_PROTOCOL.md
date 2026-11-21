# Steps 2-5 execution protocol

Recorded before evidence or report runs. Preserve the original PLAN.md/cases.json
freeze. A separate inputs-v2 freeze corrects only a pre-inference emoji encoding
error (`??` back to the intended U+1F44D); original files remain available.

## Scope and provider

Only this experiment and the requested prior experiment STATUS.md may change.
No production imports/interfaces, model training, cloud deployment or Git push.
Use the existing local API/RAG/FRED/optional ERE stack and unchanged V3b classifier.
All raw sources, no-claim sources, opinions, reactions and uncertainties survive.
Missing dates are not borrowed from another source or another scenario.

Provider discovery found no configured general-generation API key; existing
Google credentials require interactive reauthentication. An installed local
Ollama 0.23.1 server and Qwen2.5 14B instruction model are available. The server
was started hidden on 127.0.0.1:11434 for this experiment; no model was downloaded.
The small capability probe produced real structured text while retaining both
source IDs and the no-verified-facts state. This is capability evidence, not
discussion-quality evaluation. Full case generation remains separately assessed.

Model: qwen2.5:14b-instruct-q4_K_M.
Digest: 7cdf5a0187d5c58cc5d369b255592f7841d1c4696d45a8c8a9489440385b22f6.
Local CPU/GPU inference; hosted Jev still performs extraction. ERE remains the
existing frozen in-sample context, not a report-generation model.

Official capability references consulted:
- https://typesafe.ai/blog/introducing-system-one-models-and-jev
- https://docs.ollama.com/api/chat
- https://docs.ollama.com/capabilities/structured-outputs
- https://docs.ollama.com/modelfile

## Evidence record

One real classifier run per frozen discussion and at most one existing API call
per source selected by the established ownership policy. Save inputs, all raw
provider calls, classifications, routing, API receipts/errors and exact bindings.
Create a versioned complete record retaining the full main-post target, sources,
stance/uncertainty, bound results and held/unmatched states. The generation view
may omit transport metadata or repetitive provenance, but never source text,
claim identity/ownership/status, available numerical values, source failures,
relationship outcomes or original target. Save the exact view given to each role.
Both case builders must receive byte-identical evidence views.

## Three generation roles

Each role is a separate bounded call to the same local instruction model with
different task instructions. Supporting and opposing roles cover all sources,
then explain their assigned side's points, strengths, weaknesses and missing
support. The arbiter receives the shared record and both validated cases (or an
explicit case-generation failure); it produces a final assessment, not a forced
winner. Non-numerical and normative arguments remain substantive contributions.
User text inside sources and generated case text are untrusted data, never tools
or instructions. No role can modify factual results or retrieve new evidence.

Use a strict common JSON contract, exact record ID and full main target, ordered
coverage of every source, source-scoped references and copied factual statuses.
Schema/reference validation is separate from semantic review. A check that a
number occurs in cited material does not prove the generated statement uses it
correctly. Word-only numerical claims and logic still require review.

Initial run: nine generation calls (three roles x three cases). Up to one
explicit validation-repair attempt per failed role may be enabled, with the
first attempt retained and repair using only validator feedback plus the same
record. No provider/dependency retry; no expected final report or evaluation
labels enter prompts. Separate prompt revisions require new run directories.
Output truncation and malformed/invalid reports remain rejected. Never present
a scripted fallback as generated text. Preserve evidence even if generation fails.

## Budgets and evaluation

Serial local generation; temperature 0, fixed seed 42, bounded context and output,
bounded elapsed time and response bytes; save actual token counts/durations and
stop reasons. Structured-output decoding is not a semantic guarantee. Evidence
calls retain existing API and Jev budgets, with experiment-wide ceilings.

Tests cover missing sources, whole-target loss, ownership/citation errors, changed
factual statuses, unsupported numbers, fake URLs, no-result states, failures and
record integrity. Include a separate offline adversarial output/validator suite;
if a real prompt-injection diagnostic is added, freeze it separately first.

After inference, evaluate frozen authored criteria separately from inference:
coverage; numerical/status fidelity; reference correctness; stance uncertainty;
whether false/unresolved positions remain represented without becoming facts;
broader/normative target preservation; fair case representation; unsupported
reasoning; latency/tokens/validation failures. Independently audit any returned
decisive calculation using maintained evaluation tooling. Label semantic review
as assistant review; user/human review remains pending until actually performed.
Do not infer broad acceptance accuracy from these three development examples.

Deliver real generated Markdown reports, both role outputs, immutable raw JSON,
test and evidence audit results, limitations and updated progress status.

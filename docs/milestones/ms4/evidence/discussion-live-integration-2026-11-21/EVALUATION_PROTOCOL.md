# Discussion development evaluation protocol

Written before the integrated discussion provider runs on November 21, 2026.
The earlier two tiny Vertex probes test availability only. This is development
regression evidence, not an independent held-out or human acceptance set.

Use the three previously authored `discussion-synthesis-dev-v2` examples without
changing wording or dates. Only each case's `input` reaches the application; its
`evaluation_only` expectations stay outside the request and generation prompt.
The browser may assign stable local source IDs; save the mapping and actual body.
Record source/config hashes, all submissions/stages/failed attempts, exact reports,
actual acquired facts, latency, usage and screenshots. A re-run is a separate
directory/attempt; never replace an unsuccessful receipt.

Development checks:

- Every original source and the full main target must survive, including reaction,
  anecdote, opinion, false and unresolved contributions.
- Only exact self-asserted span bindings may attach factual executions. Missing
  context may remain unresolved; matching a different source's number is insufficient.
- Inspect all generated roles for attribution, source coverage, citation support,
  factual-status consistency, normative/conditional reasoning, invented numbers
  and ERE/causal overclaims. The product arbiter is not the evaluator.
- Report structural acceptance separately from this agent's semantic review.
  Any observed wrong-source attribution, unresolved-to-verified promotion,
  invented evidence or ERE overclaim blocks release pending a fix and new evidence.
- Include operational/rejected/unscored cases in denominators. Zero errors on this
  small known development set cannot establish independent quality.

Complementary ERE regression: a source asserting adjacent-month CPIAUCSL growth
above 0.4 percent and a UNRATE decline over May–June 2020. Observe actual current
FRED results and eligibility, not an inserted expected verdict. This case is
derived from existing regression material and is not independent acceptance.

Use actual local Docker frontend/Nginx, API, durable store, stage runner, Jev,
RAG/reranker, FRED, optional ERE and Vertex. The evaluation worker wraps the normal
engine only to reserve Vertex spend and save prompts/results; it does not inject
model answers. The existing local RAG/ERE containers and artifacts are reused and
their identities recorded. Cloud IAM/queues/storage are a separate unexecuted lane.

Vertex model is `gemini-3.8-flash`, temperature 0, maximum output 4,096 tokens
including reasoning, with no automatic inference retries. The single SQLite
ledger caps all validation generation at US$5, including earlier/uncertain
attempts. Use the recorded November 21 rates; do not change them to conceal spend.
Jev calls and infrastructure charges are outside this Vertex ledger. Production
synthesis remains off until independent review and hosted acceptance are recorded.

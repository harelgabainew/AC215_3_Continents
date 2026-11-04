# Harel's MS2 deliverables - October 19, 2026

## Scope and capture conditions

Captured against the existing local Docker stack, from source checkout
`b7a468b847cb335c5254da1a9bfcee5d1eeb62f2`. This is a fresh live demonstration,
not a fresh-machine build or a new full golden evaluation. The stack was already
running. Its runtime implementation was validated in the preceding
[golden integration](../../../../../golden_dataset/integration-report-2026-10-18.md).
Source checkout identity is recorded separately from container identities; this
capture does not claim every image was rebuilt from this documentation commit.

The browser used the real application at `http://127.0.0.1:5175`, without network
interception or fixture substitution. The JSON capture and browser screenshots
are separate submissions of the same claim; analysis IDs, clocks and counters can
therefore differ. No FRED key is present in these artifacts.

## A complete claim-to-calculation example

**Input:** The U.S. unemployment rate increased from May 2024 to June 2024.

1. Nginx forwards the request to the analysis API.
2. RAG searches real indexed metadata and runs the active MiniLM reranker.
   Reviewed metric grounding resolves `UNRATE`; the returned document is `UNRATE#0`.
3. Rules resolve exact observations `2024-05-01` and `2024-06-01`.
4. The API obtains official FRED observations: **3.9%** and **4.1%**.
5. The verifier checks `4.1 > 3.9` and calculates `4.1 - 3.9 = 0.2 percentage points`.
6. The application returns **SUPPORTED**, with source, date, unit and calculation
   evidence IDs. These values describe the captured response; provider revisions
   can change later runs. The returned realtime period is October 15, 2026;
   acquisition is October 19. It is not an original-release/vintage claim.

| Artifact | What it establishes |
|---|---|
| [Request](example-request.json) | Claim, input type, reference date and time zone |
| [Complete response](example-response.json) | Grounding, observations, calculation, verdict and provenance |
| [Retrieval response](retrieval-response.json) | Separate same-query search capture with real candidate metadata and reranking |
| [Readiness](readiness.json) | Live API, 1,000 indexed series, 1,288 chunks and available active reranker |
| [Live smoke report](smoke-report.json) | 13 comparisons, six amount claims and three abstention checks passed through the real stack |
| [Runtime log excerpt](runtime-log-excerpt.txt) | Actual recent reranker events; query hashes, candidate order and inference status |
| [Instances JSON](instances.json) / [command output](instances.txt) | Three healthy runtime services and completed ingestion job |

The log excerpt contains multiple recent events; it is supporting runtime context,
not a claim that every line belongs to the single selected request. The reranker
is `cross-encoder-16cd8f0835fdc919`, policy `preserve-rules-dollar-basis-v2`.
The relevance score is not a truth probability.

## Screenshots

- [Running local instances](running-instances.png): actual `docker compose ps -a`
  output rendered in a browser for readability. This is a screenshot of a command
  transcript, not the Docker Desktop interface. Raw output is linked above.
- [RAG readiness](rag-readiness.png): screenshot of the actual running HTTP endpoint.
- [Frontend input](frontend-input.png): live mode and submitted economic claim.
- [Frontend result](frontend-result.png): supported verdict and official observations.
- [Evidence map](frontend-evidence-map.png): live claim/evidence relationships.

![Running local instances](running-instances.png)

![Live claim review](frontend-result.png)

## Repeat the demonstration

After the [root setup](../../../../../README.md#setup-and-installation), from the repository root:

```powershell
docker compose ps -a
uv run --project services/api --locked python scripts/smoke_test.py
```

Then open the frontend, choose Single claim, enter the claim above and analyze it.
Inspect the source row and evidence map. For a captured request, POST the contents
of `example-request.json` to `/api/v1/analyze` through the frontend proxy and save
the response under a new filename. Do not overwrite this dated record.

## Remaining team acceptance

This handoff does not complete Martin's DVC backup distribution/restoration or
controlled chunking comparison. A final submitted-commit startup/reuse rehearsal,
team presentation rehearsal and milestone2/Canvas submission remain separate.
The [presentation](../../presentation/README.md) contains the editable deck,
source outline, speaker notes and demonstration plan.

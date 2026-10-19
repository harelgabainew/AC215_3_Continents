# Developer and validation commands

Run commands from the repository root. Python commands that import project
packages use `uv run --project services/api --locked python scripts/<name>.py`.

| Script | Purpose | External access |
|---|---|---|
| `smoke_test.py` | Live catalog, direction and quantity checks through the web proxy | Running API/RAG and FRED |
| `smoke_grounding_time.py` | Relative dates, Treasury wording and conservative date/frequency abstentions; `--in-process` validates before replacing the app | Running RAG and FRED; API/web for default HTTP mode |
| `smoke_calculations.py` | Percentage, year-over-year, annual mean and abstention checks | Running API/RAG and FRED |
| `smoke_reranker_active.py` | Verify active HTTP ordering against saved checkpoint predictions; compare live factual results with an optional pre-retirement baseline | Running stack, FRED and local evaluation output |
| `smoke_reranker.py` | Capture shadow-off baseline, then compare searches/analyses and concurrent requests in shadow mode | Running RAG/web/API and real FRED observations |
| `prepare_reranker_evaluation.py` | Prepare frozen candidate documents from saved experiment predictions for CPU evaluation | None; requires local experiment run outputs |
| `export_contract_schema.py` | Export JSON schemas from the Python contracts | None |
| `generate_examples.py` | Generate 3,000 executable templates from pinned metadata | None |
| `refresh_fred_catalog.py` | Explicitly refresh the 1,000-series metadata catalog | FRED key, loaded with `--env-file .env` |
| `evaluate_baseline.py` | Grounding development evaluation; `--live-retrieval` checks retrieval too | None unless live retrieval enabled |

The selector/verdict jobs are retired; use [Git recovery](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/research/retired-models.md)
to reproduce those historical experiments. The MiniLM training workflow remains
under `experiments/harel/semantic-grounding-2026-10/`.

Live smoke scripts can save recorded evidence with `--output`. Such files are
test records, never application fallback data. Historical scaffold/fixture
helpers in this directory are not the live analysis service.

The reranker helpers use only Python's standard library. Checkpoint export is a
separate `antagonist_ml.training.export_reranker` module. See the
[reranker report](https://github.com/harelgabainew/AC215_3_Continents/blob/c9aa7511b56e0c6cb65b6905346ba9f5093bc61c/docs/milestones/ms2/reranker-active.md)
for exact commands, required local files and before/after ordering.

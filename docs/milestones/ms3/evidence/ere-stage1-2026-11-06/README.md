# ERE stage 1: frozen data and reproducible predictor selection

**Follow-up:** Docker became available during
[stage 2](../ere-stage2-2026-11-06/README.md), and the scientific container's 43
offline checks passed with networking disabled. The initial blocker below remains
part of this stage's execution history; it is no longer the current engine state.

**Implemented offline · November 6, 2026 (Harel's session date).** Harel requested
starting the [integration plan](../../ERE_INTEGRATION_PLAN.md). This record covers
its reproduction/package foundation, not a service or UI release. Martin's
notebook and audit remain unchanged at source commit
`6ae860e126fc0d278be5be0d76c2adbb6c171512`.

## Result

The packaged method and the original notebook cells produced identical
coefficients, all candidate lag BICs and accepted-removal BICs on the same frozen
data. Both selected **three monthly lags**, removed CPI, oil price and retail sales,
and retained industrial production, policy rate and business loans. Final BIC was
**470.45021472689757**, matching Martin's saved output rounded to six decimals.

This is an **in-sample selection diagnostic**. Removing CPI's monthly growth block
does not refute an inflation/unemployment causal relationship. No held-out forecast
evaluation, direction-of-effect assessment or calibrated uncertainty was performed.
No application API, factual verdict, Jev prompt, frontend, or shared site changed.

## Data and identities

Seven native FRED histories were fetched once: UNRATE, CPIAUCSL, INDPRO, FEDFUNDS,
RSAFS, BUSLOANS and MCOILWTICO. Each contains 309 monthly observations from January
2000 through September 2025, with no missing values. The common fitted sample has
302 rows after one transformation warmup month and six lag warmup months.
Raw response bytes total 211,992.

The acquisition process recorded **UTC vintage 2026-11-05** and its actual UTC
timestamps; these are preserved independently of the November 6 session/folder
date. Do not change provenance dates to match a folder name. Historical values are
revised-data observations, not what was necessarily available at past releases.

| Record | Identity or contents |
|---|---|
| [Snapshot manifest](snapshot-manifest.json) | `1622076668a96b251c7782c8c587f5716eff96125ef3396cb898fe0eea2525d9`; request bounds, vintage and seven raw-file SHA256 hashes |
| [Run manifest](run-manifest.json) | `337269060e00f6b9d79b3cd062d17d891c9c10a59d1d851e931ee99bbd5ae22e`; source hashes, dependency lock hash, package versions and output hashes |
| [Selection report](selection-report.json) | Per-variable ADF/transform results, complete lag scores, removal history, coefficients, ordered features, sample and limitations |
| [Notebook parity](notebook-parity.json) | Zero maximum coefficient/lag-BIC/removal-BIC differences on common inputs; historical rounded-output comparison |

These compact records are prepared for Git as scientific evidence. Exact raw histories and the
complete report directory currently live only under ignored
`artifacts/ere/martin-pilot-2026-11-06/{history,selection}/` on Harel's machine.
They have not been uploaded to GCS/DVC or independently restored from cloud.
An input manifest alone is not a downloadable dataset.

## Code and reproducibility

The reusable package is in `ml/src/antagonist_ml/ere/`:

- `history.py` acquires bounded snapshots, preserves raw decimals and hashes,
  rejects incomplete responses/redirects/credential echoes, and verifies reloads.
- `features.py` validates monthly continuity before lagging and applies the
  explicit ADF levels-or-monthly-percentage-change policy. Missing months/values,
  invalid percentage denominators, constant or non-finite data are rejected.
- `selection.py` fits candidate lag orders on identical rows, removes whole
  predictor blocks only on lower BIC, preserves target lags and rejects singular
  designs or insufficient residual degrees of freedom.
- `runner.py` validates the exact experimental pilot config, binds the snapshot,
  dependencies and source hashes, then writes a new report bundle with its
  manifest last. Existing snapshots/runs cannot be overwritten.

The [pilot config](https://github.com/harelgabainew/AC215_3_Continents/blob/e72a3beee47f585a27e2e23b9f06835e6c294a66/configs/ere_pilot.yaml) is intentionally limited
to notebook reproduction. It is marked `experimental_not_released`; it does not
advertise catalog-wide model coverage. Its feature order is canonical so YAML key
reordering cannot change selection ties. The scientific extra is optional and
locked to Python 3.13, NumPy 2.5.4, pandas 3.1.1, SciPy 1.18.1 and statsmodels 0.15.0.
The normal API does not install this extra or call these modules.

From the repository root, PowerShell:

```powershell
# New acquisition: uses the local FRED credential without displaying it.
uv run --link-mode copy --project ml --extra ere --locked --isolated --env-file .env python -m antagonist_ml.ere.runner snapshot --config configs/ere_pilot.yaml --output artifacts/ere/my-run/history

# Offline replay: use the existing verified snapshot to reproduce its numbers.
uv run --link-mode copy --project ml --extra ere --locked --isolated python -m antagonist_ml.ere.runner select --config configs/ere_pilot.yaml --snapshot artifacts/ere/martin-pilot-2026-11-06/history --output artifacts/ere/my-replay/selection

uv run --link-mode copy --project ml --extra ere --locked --isolated python -m pytest -q tests/ml
docker build --target ere-tests -f ml/Dockerfile -t antagonist-ere-tests .
docker run --rm --network none antagonist-ere-tests
```

Use fresh output directories. A new current-vintage fetch may change results;
do not call it reproduction of an old snapshot. `--isolated --link-mode copy`
avoids the observed OneDrive lock/hardlink errors in the old local ML environment.
Downloads validate completely before writing raw files; the acquisition budget
is cooperative between chunks/series, with bounded HTTP waits, not a hard
interrupt of an in-flight read.

## Validation and limits

- 48 tests passed in the full locked ML suite (existing exporter plus new ERE
  features, selection, history and runner checks). The subsequently added
  profile-order regression also passed separately: 49 distinct ML tests validated.
- 58 existing API contract/argument-pipeline tests passed using the API's locked
  environment; its installed dependencies did not include the scientific extra.
- Original notebook computation was rerun offline on the same snapshot, without
  importing experiment code into the reusable package or changing the notebook.
- A separate `ere-offline` GitHub Actions job builds the `ere-tests` Docker target
  and runs with network disabled. The existing lightweight ML target keeps its
  previous dependency boundary and excludes the scientific test files.
- Local Docker build validation could not start: `dockerDesktopLinuxEngine` named
  pipe was absent, although Docker Desktop's start command reported it running.
  Container-build/CI success is therefore **not established** by the local tests.

## Remaining work and handoff

The app's ordinary inflation interpretation is year-over-year; this pilot's CPI
transform is monthly growth. A reviewed matching metric profile, temporal scope,
control policy and ambiguity handling are still needed before application routing.
Service packaging, artifact loading/serving, contract/UI changes, held-out
evaluation, forecast intervals and cloud delivery remain later stages.

Pam's data handoff: obtain the exact ignored history/report directories, verify
them with `load_snapshot` and these manifest hashes, publish a dedicated immutable
ERE dataset/report version, and demonstrate restore into an empty location before
promoting shared DVC pointers. Do not overwrite the existing Chroma pointer or
upload all of `artifacts/`. Cloud training/logging/deployment is separate from this
local fitted diagnostic. Harel/Martin still need to agree the released model's
scientific scope; this implementation does not invent that sign-off.

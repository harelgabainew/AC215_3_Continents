# Evaluation data and provenance

`challenge.jsonl` is a frozen **independently agent-authored challenge set**, not a human-labelled or naturally occurring benchmark. Its 112 claims were authored by a separate research agent without reading the experiment's training/development templates or model predictions. Official FRED metadata identifies each series; it does not establish whether the authored numerical claim is true. There are no guessed supported/refuted labels in this file.

`challenge.manifest.json` records the SHA-256 of both the challenge and the source catalog. `build_challenge.py` contains the authored sentences and deterministically assembles their metadata fields. Run it only to reproduce the frozen file, not to tune examples after seeing predictions. Any later correction must produce a new version and record which scores need recomputing.

| Partition | Count | Purpose |
| --- | ---: | --- |
| Answerable | 72 | Identify one series and a complete calculation specification |
| Ambiguous | 20 | Preserve missing choices instead of forcing a series or calculation |
| Unsupported inference | 10 | Reject causal, counterfactual, normative, forecast and individual-level conclusions |
| Out of coverage | 10 | Recognize absent catalog topics, missing observations, frequency mismatch and unavailable vintages |

The 72 answerable claims cover 67 series: 69 exact point comparisons and three explicit annual means. Frequency coverage is 49 monthly, 11 daily, eight quarterly and four weekly cases. Operators comprise 40 increases, 27 decreases and five unchanged comparisons. The words in the claims state a direction to check; they are not assertions that this direction is supported by the data.

Coverage includes seasonal adjustment, rate versus headcount, price levels versus growth rates, real versus nominal values, core versus headline prices, geography, age, survey populations, Treasury maturities, mortgage versus Treasury rates, initial versus continued benefit claims, deficits, exchange-rate quotation and relative dates. Zero normalized exact claim texts overlap the existing 174-row golden dataset. This does not mean the underlying economic topics or observations are independent.

## Interpretation and scoring

- `status` describes whether the economic question is sufficiently specified and covered under this experiment's evidence policy. It does **not** mean today's production grammar already supports that wording or frequency.
- `relevant_series_ids` is a single target for answerable claims. Other statuses may list several relevant candidates or none. Exclude those other statuses from primary single-target accuracy/Recall@k; evaluate abstention separately.
- `spec` contains the intended structured interpretation, not a verdict. First-of-month and quarter-start ISO dates are FRED observation labels. A first-of-month label represents the month's measurement, not a daily value measured that morning. For `annual_mean`, the January 1 dates identify the two calendar years whose 12 monthly observations must be averaged.
- Every claim has `reference_date` and `time_zone`. The two relative-date answerable claims override the default date to fixed historical anchors; the three annual means use explicit complete calendar years.
- `operator` compares the later `period_b` with the earlier `period_a`. A numerical verdict must come from fresh or provenance-recorded FRED observations, with no nearest-date substitution and no fabricated missing values.
- All currently answerable challenge cases use `absolute_change`. The set does not measure quantitative relative-change extraction accuracy. It also does not claim robust unseen-country or natural-user performance.
- Nonanswerable status distinctions are experimental policy labels. In particular, a fully named daily measurement of a monthly series is `out_of_coverage`; vague relative wording can instead be `ambiguous`. Report confusion between these adjacent categories rather than hiding it inside overall accuracy.
- Freeze model code, training data, hyperparameters and thresholds before scoring this set. Never mine its failures into the current run's training data. Use a separately versioned future experiment for such changes.

## Relationship to the repository's golden dataset

`golden_dataset/golden_claims.jsonl` contains 174 **team-authored** economic claims with machine-computed labels, using `golden_dataset/checks.jsonl` as the interpretation specification. It is a useful separate real-FRED verification set. Some claims deliberately admit several readings; its conventions must not silently become single-series retrieval labels. Claims sharing observations belong in one split. Neither that dataset nor this challenge is the natural-claim benchmark called for by REQ-ML-005.

## Actual official-release language

`official_releases.jsonl` contains 24 exact excerpts from four archived BLS/BEA releases, with a separate hash and provenance record in `official_releases.manifest.json`. Unlike the challenge set, the sentences were written by federal statistical agencies. An agent selected and annotated them, without independent human label review. This is a small, nonrandom convenience sample, not a representative benchmark of user claims.

All excerpts were programmatically confirmed as contiguous substrings of retrieved primary-source text after whitespace normalization. Some excerpts are a complete clause rather than a full sentence. The words are not paraphrased. Source URLs, release dates and surrounding context are preserved on each row. BLS direct Python downloads returned HTTP 403; the web retrieval tool successfully supplied the primary-source pages.

These claims expose real requirements that directional synthetic examples can miss: exact or rounded changes, level assertions, several assertions in one clause, year-over-year calculations, annualized quarterly growth, qualitative tolerance, source coreference and historical release vintages. Therefore every `spec` is null and `capability.calculation_ready` is false. `source_reading` preserves the richer intended calculation as an experimental annotation; it is not an executable production specification.

There are 22 contextually answerable claims, one ambiguous qualitative claim and one absent-catalog case. The answerable status means sufficient **with the supplied source context and appropriate vintage evidence**, not supported by the present parser/evaluator. The phrase “little changed” must not be treated as exact equality. The real-GDI excerpt must not map to nominal GDI merely because the exact real-GDI series is absent from the pinned catalog.

For retrieval, score eligible single-target rows separately and identify any use of source context. The default retrieval experiment sees the excerpt's `text` alone, not the stored `source.context`: missing CPI/coreference, date or adjustment context is therefore a task limitation, not automatically a model mistake. Contextually answerable labels must not be scored as text-only sufficiency labels. For structured extraction, report these rows as unsupported by the current scoring schema instead of scoring a fabricated directional interpretation. Never treat official authorship as a supported verdict or compare original release numbers with revised observations without acknowledging vintage differences.

`check_official_vintages.py` separately checks twelve numeric BLS excerpts directly against real FRED observations using `realtime_start = realtime_end = release_date`. It preserves credential-free response snapshots and an auditable report under `../runs/official-vintage/`. It checks annotated quantities, rounded percentage changes and levels; it does not run trained claim extraction and does not add vintage support to the production application. Run it after other FRED acquisition to avoid overlapping request loads:

```powershell
uv run --env-file .env --no-project python experiments/harel/semantic-grounding-2026-10/data/check_official_vintages.py
```

The October 17, 2026 run passed **12/12 original-vintage numerical checks**. Returned FRED real-time dates matched the requested release dates on all twelve responses. This covered payroll and unemployment changes, levels and rounded counts, three-month participation-rate equality, hourly earnings, and monthly/yearly CPI changes. The result validates these twelve annotated calculations against the original publication vintage, not all 24 claims and not model extraction accuracy.

## Official sources inspected

- [FRED series metadata API](https://fred.stlouisfed.org/docs/api/fred/series.html): title, units, frequency, adjustment, coverage and optional notes. The actual experiment catalog is the pinned `configs/fred_catalog.json` snapshot, acquired on October 15, 2026.
- [FRED observations API](https://fred.stlouisfed.org/docs/api/fred/series_observations.html): observation dates, values, real-time periods, aggregation and vintages. A historical claim reference date alone does not select a historical data vintage.
- [BLS labor-force definitions](https://www.bls.gov/cps/definitions.htm), [UNRATE](https://fred.stlouisfed.org/series/UNRATE), [UNEMPLOY](https://fred.stlouisfed.org/series/UNEMPLOY) and [U6RATE](https://fred.stlouisfed.org/series/U6RATE): labor-force percentages, headcounts and broader underutilization describe different quantities.
- [CPIAUCSL](https://fred.stlouisfed.org/series/CPIAUCSL): the CPI is a price level; a change in the index defines an inflation measure. Falling inflation does not imply a falling price level.
- [GDP](https://fred.stlouisfed.org/series/GDP) and [GDPC1](https://fred.stlouisfed.org/series/GDPC1): current-dollar output and inflation-adjusted output differ in units and interpretation.
- [Vermont unemployment](https://fred.stlouisfed.org/series/VTUR) and [teenage unemployment](https://fred.stlouisfed.org/series/LNS14000012): real FRED series whose exact concepts are absent from the pinned catalog. These are catalog limits, not statements that the data do not exist elsewhere.
- [BLS February 2024 Employment Situation release](https://www.bls.gov/news.release/archives/empsit_03082024.htm): released March 8, 2024, after the March 1 historical cutoff in the vintage challenge.
- [BLS June 2024 CPI release](https://www.bls.gov/news.release/archives/cpi_07112024.htm): monthly adjusted changes and twelve-month unadjusted changes published July 11, 2024.
- [BEA June 2024 Personal Income and Outlays](https://www.bea.gov/news/2024/personal-income-and-outlays-june-2024): published July 26, 2024; PCE prices, spending and income excerpts.
- [BEA second-quarter 2024 GDP third estimate](https://www.bea.gov/news/2024/gross-domestic-product-third-estimate-corporate-profits-revised-estimate-and-gdp-0): published September 26, 2024; annualized growth and revision examples.

## Historical baseline architecture caveat — October 17

The bounded selector mentioned below was later [retired](../../../../docs/research/retired-models.md). Current grounding is rule based; MiniLM reranks metadata candidates. These frozen dataset definitions and original experiment results are unchanged.

The attached proposal describes a keyword-first baseline. The repository actually uses the pinned `google/embeddinggemma-2` encoder and Chroma semantic retrieval, with exact-ID shortcuts and reviewed-alias promotion. `services/rag_api/chroma_store.py` implements this behavior. An additional lexical baseline is useful, but it must not be presented as the current production retriever. Retrieval rank alone is not permission to calculate: grounding uses exact IDs, approved aliases or the optional bounded selector, and the deterministic verifier remains responsible for evidence and arithmetic.

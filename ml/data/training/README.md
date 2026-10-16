# Series-selection pilot v1

The corrected primary modeling target has its own `verdict_v1.jsonl`: 1,206
synthetic four-label examples (810/192/204 train/validation/test). It includes
recorded, modified and explicitly synthetic evidence. See the
[verdict dataset and evaluation description](../../../docs/milestones/ms2/verdict-model.md).
The series-selection dataset below is retained separately as an upstream helper
and the recorded source pairs for deterministic verdict-dataset generation.

`series_selector_v1.jsonl` contains 288 **synthetic** claims: 192 train,
48 validation, 48 test. Three supported series (UNRATE, PAYEMS, CPIAUCSL)
and an explicit rejection class are balanced within each split.

There are 12 wording/date families. The first eight are training, the next two
validation, and the last two test. Each family has two subject variants per
class and all three direction predicates. All variants and source evidence stay
in one split; overlap checks reject repeated subjects, text or evidence pairs.
The test set therefore has **16 distinct subjects**, not 48 independent claims.
All series classes are present in training; this is not an unseen-series test.

Supported claims use real May/June observations for 2014–2025, acquired through
72 exact-date FRED requests. Source values, timestamps and realtime intervals
are retained per example, not as a reusable time-series database. The trained
selector consumes only subject text; dates and numeric values are not features.
Expected series IDs come from the authored logical forms; verdicts use independent
rational comparisons and must agree with the production verifier before saving.

Unsupported examples describe a different population, adjustment, metric or
ambiguous subject. They have no invented observations or numeric verdict.
Every record is labeled synthetic. No human review or natural-claim collection
is claimed. Wording is deliberately controlled and does not cover arbitrary prose.

`series_selector_v1.manifest.json` records content hashes and split counts.
Rebuild explicitly with `scripts/build_training_dataset.py`; FRED revisions can
change the dataset, so preserve the old artifact/report when starting another run.

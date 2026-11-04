# Historical records and archival policy

Keep useful history with explicit dates, source identity and a current pointer.
Preserve original results, failure reports, author attribution, decision rationale
and submitted artifacts. A later implementation must not be written into an earlier
record as though it already existed.

## Where history lives

- [MS2 records](../milestones/ms2/README.md), dated evidence, experiments and decision
  records remain at their existing paths. Add small supersession notes where needed.
- [Earlier MS3 plans](../milestones/ms3/README.md) remain accessible. The November 3
  audit target stays unchanged at its exact pin.
- The earlier [project guide](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/PROJECT_GUIDE.md),
  [SRS](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/SRS.md),
  [tracker](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/PROJECT_TRACKER.md)
  and [team map](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/docs/team/README.md)
  preserve the full pre-alignment baseline, including original requirement/task IDs
  and pending confirmations.
- The removed root `README.draft.md` is recoverable
  [at that same commit](https://github.com/harelgabainew/AC215_3_Continents/blob/f1ca95c980204439a7258d7d0b641edbd41e0105/README.draft.md).
  It was byte-identical to the published root README; one maintained entrypoint is sufficient.

No bulk copying of old files is needed. Prefer an in-place historical label and
current-source link. If a file is moved, repair inbound links and retain a redirect
where readers rely on its original path. Historical commands should name the
appropriate checkout; they are not current startup instructions.

## External prototype references

Earlier notes named these locations outside this repository. Their contents and
submission status were not verified during this documentation pass:

- `mvps/Antagonist/Evidence_Forum_PRD.md`, `Evidence_Forum_SRS (2).md`,
  `Evidence_Forum_TDD.md`, `Evidence_Forum_Project_Blueprint_v1.pdf`.
- `mvps/Evidence Forum/evidence_forum_{PRD,SRS,TDD}.md`.
- `mvps/antagonist-mvp/` (old hosted-demo reference).

Do not treat these as missing repository files, current specifications or proof of
implemented behavior. Review purpose and provenance before importing any material.

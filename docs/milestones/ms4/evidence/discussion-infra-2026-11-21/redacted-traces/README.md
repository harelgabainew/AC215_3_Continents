# Discussion metadata traces

These exports use `scripts/export_discussion_trace.py` against saved public job
envelopes. They omit raw source text, authors, quoted evidence, URLs and generated
prose. Source identifiers become local aliases; unknown free-text model/error
identifiers become fingerprints. Permitted dates, series IDs and statuses remain
potentially identifying metadata, so this is not an anonymity guarantee.

| Trace | Observed envelope outcome | Purpose |
|---|---|---|
| [First provider attempt](first-provider-job.json) | Generated roles unavailable/rejected | Preserves the earlier failed attempt |
| [Final representative A](final-representative-a.json) | Partial job; all three roles completed | Metadata from saved job beginning `56da` |
| [Final representative B](final-representative-b.json) | Partial job; all three roles completed | Metadata from saved job beginning `9a458` |
| [Final representative C](final-representative-c.json) | Partial job; all three roles completed | Metadata from saved job beginning `f118` |
| [Final representative D](final-representative-d.json) | Partial job; all three roles completed | Metadata from saved job beginning `5290` |

The [A/B/C/D receipt](final-representatives-abcd-receipt.json) records source/output
hashes and the exporter version. It links existing evidence without copying
discussion bodies. A completed generation role is distinct from a fully complete
job and from independent semantic acceptance. Role token totals exclude earlier
failed calls, uncertain reservations and Jev usage; use the evaluation ledger for
the bounded validation-spend record.

The final development review still found material cross-source authority wording
in generated prose despite correct stored facts and structurally accepted roles.
Semantic release acceptance remains blocked; the metadata exports cannot replace
review of the original evidence and prose.

A later production safeguard rejects the observed source-authority pattern
without a cited checked observation. It has offline regression validation only;
these saved live jobs predate that safeguard and remain unchanged. No new worker
or paid model run validates the final guard.

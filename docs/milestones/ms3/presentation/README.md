# MS3 presentation source

[One-request terminal trace](LIVE_TRACE_DEMO.md): copy the browser's `analyze`
response and run `python scripts/trace_analysis.py` to display matching service
logs, Jev extraction, retrieval, deterministic evidence and optional ERE context.
Requires cloud log access; local and explicitly recorded rehearsal modes are available.

**Presentation reference · prepared November 17, 2026 · source baseline `b27cbb4`.**

[PowerPoint draft v1](MS3_TECHNICAL_PROGRESS_DRAFT_v1.pptx) is the editable
18-slide working presentation. It includes speaker notes, native architecture
diagrams and tables, plus a crop of recorded application evidence. It is a draft
for refinement, not the final submission.

[Generative, deterministic and probabilistic](GENERATIVE_DETERMINISTIC_PROBABILISTIC_DRAFT_v1.pptx)
is a separate three-slide explanation with examples and speaker notes, added
November 18. It uses the same visual style as the main deck.

Start with [MS3 Technical Progress](MS3_TECHNICAL_PROGRESS_PRESENTATION.md).
It is the project-level Markdown source for generating the milestone presentation:
16 suggested slides, speaker notes, local/cloud architecture diagrams, data and
model provenance, measured experiments, recorded demo assets, evaluation,
monitoring, challenges and next steps.

The structure follows the earlier TA feedback, with accomplishments and remaining
work updated for **Milestone 3**. The speaking sequence targets 15 minutes;
the notes and appendices are reference material to select from, not a script
to read in full.

[Jev and ERE Integration](JEV_ERE_MS3_SUMMARY.md) is the companion deep dive into
the argument-processing and statistical-context integration contribution. It was
moved here from `artifacts/ms3-presentation/jev-ere-ms3-summary.md`; its source
content and pinned references were preserved.

Both documents distinguish implemented code, dated offline/live/cloud evidence
and future work. Their preparation did not rerun providers, training, application
tests or cloud checks. The technical source includes the November 12 local CI
repair evidence as well as earlier integration and deployment records.

Use the primary Markdown file as the presentation-generation input and the
companion for additional Jev/ERE detail. Original experiment records, screenshots
and scientific reports remain in their existing source directories.


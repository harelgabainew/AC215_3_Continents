# docs/research

Owners: Harel (model/evaluation), Martin (data). Updated October 17, 2026.

Interpreted findings with provenance and limitations: data card, model card, annotation protocol, evaluation report. No fabricated or estimated scores; unmeasured values are written as **unmeasured**.

- [Model card](model-card.md): active MiniLM model and retired classifier records.
- [Evaluation report](evaluation-report.md): recorded results and their limits.
- [Data card](data-card.md): catalog, training/evaluation origins and stored evidence.
- [Annotation protocol](annotation-protocol.md): human-review work still to complete.

The detailed A/B/C/D methods and failures live in the
[dated experiment report](../../experiments/harel/semantic-grounding-2026-10/README.md).
Only A has an active RAG candidate-ordering integration; B/C/D remain experimental. The
[runtime validation](../milestones/ms2/reranker-active.md) is separate from model
quality evaluation and does not establish independent human acceptance.

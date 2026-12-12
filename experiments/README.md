# Active training workspaces

These two directories remain at their established paths because Docker, CI and
Vertex/Pulumi use them. Serving code does not import them.

- [Frozen retrieval/training recipe](harel/semantic-grounding-2026-10/README.md):
  shared retrieval implementation, immutable development data, original trainer
  and its evaluation/provenance records. Run `just test-training`.
- [Vertex reranker pipeline](pam/reranker-vertex-ai/README.md): maintained cloud
  training, comparison, release gate, publication and Pulumi configuration. Run
  `just test-training-pipeline`; cloud operations follow its runbook.

Inactive notebooks, prototype placeholders, prompt iterations and raw experiment
receipts were removed from the working tree during v1 consolidation. Their
original contents, authorship and hashes remain in the
[archive index](../archive/README.md). They are not runtime fallback data.

Do not add model weights or personal scratch output here. Use ignored
`artifacts/` for local work and versioned external storage for published models.

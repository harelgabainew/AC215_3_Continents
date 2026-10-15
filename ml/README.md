# ml — generation, training, evaluation, inference

> **TODO — Milestone 2** (team goal, M2-T) · Owner: Harel · Reviewers: Martin, Pam · Tracker: MS2-014 – MS2-018 · SRS: REQ-GRD-001–003, REQ-ML-001–008, REQ-OPS-007

Offline training job plus an inference loader that the API imports. Training never runs on app startup or on a request.

**To complete for MS2:**
- Synthetic claim generator built from real FRED observations (values and retrieval time stored per example) and logical forms. Every mutation is re-executed before it gets a label.
- Origin labels (`synthetic` / `team_authored` / `natural`) and family-grouped splits with an overlap audit.
- Annotation protocol and a natural evaluation set (planning target 30–50; report the actual count).
- Baseline B: a trained indicator selector (e.g. linear classifier over fixed embeddings) plus explicit date/operator rules (D04).
- Compare against Baseline A (metadata retrieval). Metrics: Recall@K, MRR, accuracy, macro-F1, coverage, and error among decided claims, reported by origin.
- Artifact bundle: label map, preprocessing/embedding revision, commit, split hashes, seed, hyperparameters, metrics, loading instructions.
- `ClaimGrounder` inference loader with golden tests run outside the training process.

**Future milestone:** V1 structured parser / transformer fine-tune, learned retriever/reranker (FUT-001), claim–evidence relation and aggregation models, calibrated confidence (FUT-007).

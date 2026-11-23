"""Download both pinned upstream models into HF_HOME once, at image build time.

Training then runs with --local-files-only, so it needs no network for models.
"""

from sentence_transformers import CrossEncoder, SentenceTransformer

from train_reranker import BI_MODEL, CROSS_MODEL, REVISIONS

SentenceTransformer(BI_MODEL, revision=REVISIONS[BI_MODEL], device="cpu")
CrossEncoder(CROSS_MODEL, revision=REVISIONS[CROSS_MODEL], device="cpu", max_length=256, num_labels=1)

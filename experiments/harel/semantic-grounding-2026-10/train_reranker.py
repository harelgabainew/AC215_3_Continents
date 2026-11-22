"""Train only model A; new runs never replace the selected production checkpoint."""

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import random

from retrieval import (
    BI_MODEL, CROSS_MODEL, DOCUMENT_VERSION, FINGERPRINT, SEED, Corpus,
    encode_predictions, metric_rows, mine_pairs, read_rows, relevant, rerank,
    train_crossencoder, write_json, write_jsonl,
)
from services.rag_api.catalog import RERANKER_CATALOG_FINGERPRINT

HERE = Path(__file__).resolve().parent
REVISIONS = {
    BI_MODEL: "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    CROSS_MODEL: "233902d25c440f23af6f7d6e94d2946bac0bee0a",
}


def prepare_rows(path, corpus, smoke=False):
    rows = read_rows([path])
    train = [r for r in rows if r["split"] == "train" and r["status"] == "answerable" and len(relevant(r)) == 1]
    evaluate = [r for r in rows if r["split"] != "train" and r["status"] == "answerable" and len(relevant(r)) == 1]
    if not train or not evaluate:
        raise ValueError("Unambiguous training and held-out evaluation rows are required")
    normalize = lambda row: " ".join(row["text"].casefold().split())
    if {normalize(r) for r in train} & {normalize(r) for r in evaluate}:
        raise ValueError("Evaluation text duplicates training text")
    if any(relevant(r) - set(corpus.ids) for r in rows):
        raise ValueError("A row references a series outside the pinned catalog")
    excluded = set().union(*(relevant(r) for r in rows if "unseen_family" in r["tags"]))
    data_manifest = path.parent / "manifest.json"
    if data_manifest.exists():
        manifest = json.loads(data_manifest.read_text(encoding="utf-8"))
        if manifest.get("catalog_sha256", FINGERPRINT) not in (
            FINGERPRINT, RERANKER_CATALOG_FINGERPRINT,
        ):
            raise ValueError("Dataset catalog does not match the pinned catalog")
        expected = manifest.get("development_sha256")
        if expected and hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError("Dataset bytes differ from their frozen manifest")
        excluded.update(manifest.get("heldout_catalog_series_ids", []))
    if excluded & set().union(*(relevant(r) for r in train)):
        raise ValueError("A held-out series appears as a training positive")
    return (train[:4], evaluate[:4], excluded) if smoke else (train, evaluate, excluded)


def parameter_hash(model):
    import torch

    digest = hashlib.sha256()
    for name, parameter in model.model.named_parameters():
        digest.update(name.encode())
        digest.update(parameter.detach().cpu().contiguous().view(torch.uint8).numpy().tobytes())
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=HERE / "data/development.jsonl")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--smoke", action="store_true", help="Train on four queries and evaluate four; diagnostic only")
    parser.add_argument("--local-files-only", action="store_true", help="Require both pinned upstream models in the Hugging Face cache")
    args = parser.parse_args()
    # Refuse overwrite before any downloads, expensive work or writes.
    if args.output.exists():
        parser.error("Choose a new output directory; training runs are immutable")

    import numpy as np
    import torch
    from sentence_transformers import CrossEncoder, SentenceTransformer
    from sklearn.feature_extraction.text import TfidfVectorizer
    from transformers import set_seed
    from antagonist_ml.catalog import CATALOG

    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    set_seed(SEED)
    random.seed(SEED)
    np.random.seed(SEED)
    torch.set_num_threads(4)
    corpus = Corpus()
    train, evaluate, excluded = prepare_rows(args.data, corpus, args.smoke)
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = {
        "workflow": "reranker-only-cpu-v1",
        "run_kind": "smoke" if args.smoke else "full",
        "status": "started",
        "code_sha256": {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in ["train_reranker.py", "retrieval.py"]},
        "environment_lock_sha256": hashlib.sha256((HERE / "uv.lock").read_bytes()).hexdigest(),
        "signature": {
            "input_sha256": {args.data.name: hashlib.sha256(args.data.read_bytes()).hexdigest()},
            "catalog_sha256": FINGERPRINT, "document_version": DOCUMENT_VERSION,
            "seed": SEED, "epochs": 3, "learning_rate": 2e-5,
            "negative_count": 4, "max_length": 256, "cross_batch_size": 16,
            "excluded_training_negative_series": sorted(excluded),
        },
        "retrieval_compatibility": {
            "embedding_revision": CATALOG["embedding_revision"],
            "source": "pinned configs/catalog.yaml; no running RAG dependency",
        },
        "model_revisions": REVISIONS,
        "packages": {name: importlib.metadata.version(name) for name in [
            "torch", "sentence-transformers", "transformers", "datasets", "accelerate", "scikit-learn", "numpy",
        ]},
        "device": "CPU", "catalog_series": len(corpus.ids), "catalog_chunks": len(corpus.documents),
        "training_queries": len(train), "evaluation_queries": len(evaluate),
        "selection_policy": "Fixed three epochs, seed 42; no evaluation-based selection or tuning",
        "limitations": [
            "Reused metadata-derived examples; not an independent natural-claim benchmark",
            "Evaluation candidates come from frozen MiniLM, not the production EmbeddingGemma index",
            "Smoke runs validate execution only; no model promotion or quality claim",
            "CPU recipe; exact original CUDA weights are not promised",
        ],
    }
    write_json(args.output / "manifest.json", manifest)
    encoder = SentenceTransformer(BI_MODEL, revision=REVISIONS[BI_MODEL], device="cpu", local_files_only=args.local_files_only)
    encoder.max_seq_length = 256
    candidates, _, vectors = encode_predictions(encoder, corpus, evaluate, "cpu")
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode")
    lexical = vectorizer.fit_transform(corpus.documents)
    _, pairs, audit = mine_pairs(train, corpus, encoder, vectors, vectorizer, lexical, excluded)
    del encoder
    write_jsonl(args.output / "training_negatives.jsonl", audit)
    cross = CrossEncoder(CROSS_MODEL, revision=REVISIONS[CROSS_MODEL], device="cpu", max_length=256, num_labels=1, local_files_only=args.local_files_only)
    before_parameters = parameter_hash(cross)
    before, _ = rerank(cross, corpus, evaluate, candidates, "cpu", 5)
    train_crossencoder(cross, pairs, args.output / "crossencoder", "cpu")
    after, _ = rerank(cross, corpus, evaluate, candidates, "cpu", 5)
    after_parameters = parameter_hash(cross)
    if before_parameters == after_parameters:
        raise RuntimeError("Training did not change model parameters")
    write_json(args.output / "evaluation.json", {
        "candidate_source": "frozen all-MiniLM-L6-v2; not production RAG",
        "before": metric_rows(evaluate, before), "after": metric_rows(evaluate, after),
        "run_kind": manifest["run_kind"],
    })
    write_jsonl(args.output / "evaluation.predictions.jsonl", [
        {"id": r["id"], "split": r["split"], "target": sorted(relevant(r)), "before": before[r["id"]], "after": after[r["id"]]}
        for r in evaluate
    ])
    weights = args.output / "crossencoder/model/model.safetensors"
    manifest.update({
        "status": "complete", "training_pairs": len(pairs),
        "parameter_hash_before": before_parameters, "parameter_hash_after": after_parameters,
        "trained_weights_sha256": {"crossencoder": hashlib.sha256(weights.read_bytes()).hexdigest()},
    })
    write_json(args.output / "manifest.json", manifest)
    print(json.dumps({"output": str(args.output), "run_kind": manifest["run_kind"], "training_queries": len(train), "training_pairs": len(pairs), "weights_changed": True}), flush=True)


if __name__ == "__main__":
    main()

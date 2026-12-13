"""Train only model A for a chosen device and epoch count; new runs never replace the production checkpoint.

Copy of experiments/harel/semantic-grounding-2026-10/train_reranker.py at 1e18617.
Changes: --epochs, --device, --image, Weights & Biases logging, and the manifest
fields they need. train_crossencoder below is retrieval.train_crossencoder with
an epoch count and W&B reporting. Everything else is imported unchanged from
Harel's retrieval.py.
"""

import argparse
import hashlib
import importlib.metadata
import json
import math
import os
from pathlib import Path
import random
import sys
import time

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "harel" / "semantic-grounding-2026-10"
sys.path.insert(0, str(SOURCE))

from retrieval import (  # noqa: E402
    BI_MODEL, CROSS_MODEL, DOCUMENT_VERSION, FINGERPRINT, SEED, Corpus,
    encode_predictions, metric_rows, mine_pairs, read_rows, relevant, rerank,
    write_json, write_jsonl,
)
from services.rag_api.catalog import RERANKER_CATALOG_FINGERPRINT  # noqa: E402

REVISIONS = {
    BI_MODEL: "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    CROSS_MODEL: "233902d25c440f23af6f7d6e94d2946bac0bee0a",
}
WANDB_PROJECT = "reranker-vertex-ai"
RUN_FILES = ["manifest.json", "evaluation.json", "evaluation.predictions.jsonl", "crossencoder/training.json"]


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
        # Same check as Harel's trainer since dc390b8: the stock/flow classification
        # changed the full catalog fingerprint but not the reranker's.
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


def validate_loss(history, *, smoke):
    """Check raw logged intervals and the final aggregate before saving weights."""
    losses = [record["loss"] for record in history["history"] if "loss" in record]
    for value in [*losses, history["metrics"].get("train_loss")]:
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError("Missing or invalid training loss")
    # A four-query smoke job can finish before the first logging interval.
    if not smoke and (len(losses) < 2 or losses[-1] >= losses[0]):
        raise ValueError("Full training requires at least two logged losses and a lower final loss")


def train_crossencoder(model, training: list[dict], output: Path, device: str, epochs: int, *, smoke: bool) -> dict:
    """retrieval.train_crossencoder with `epochs` and report_to=["wandb"]; otherwise identical."""
    import torch
    from datasets import Dataset
    from sentence_transformers.cross_encoder import CrossEncoderTrainer, CrossEncoderTrainingArguments
    from sentence_transformers.cross_encoder.losses import BinaryCrossEntropyLoss

    args = CrossEncoderTrainingArguments(
        output_dir=str(output / "checkpoints"), num_train_epochs=epochs,
        per_device_train_batch_size=16, learning_rate=2e-5, warmup_ratio=0.1,
        save_strategy="no", logging_steps=30, logging_nan_inf_filter=False, report_to=["wandb"], seed=SEED, data_seed=SEED,
        fp16=device.startswith("cuda"), dataloader_num_workers=0,
    )
    loss = BinaryCrossEntropyLoss(model, pos_weight=torch.tensor(4.0, device=device))
    trainer = CrossEncoderTrainer(model=model, args=args, train_dataset=Dataset.from_list(training), loss=loss)
    started = time.perf_counter()
    result = trainer.train()
    history = {"seconds": time.perf_counter() - started, "metrics": result.metrics, "history": trainer.state.log_history}
    write_json(output / "training.json", history)
    validate_loss(history, smoke=smoke)
    model.save_pretrained(str(output / "model"))
    return history


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=SOURCE / "data/development.jsonl")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--epochs", type=positive_int, default=3, help="Harel's recipe uses 3")
    parser.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    parser.add_argument("--image", help="Container image digest; recorded in the manifest only")
    parser.add_argument("--smoke", action="store_true", help="Train on four queries and evaluate four; diagnostic only")
    parser.add_argument("--local-files-only", action="store_true", help="Require both pinned upstream models in the Hugging Face cache")
    args = parser.parse_args(argv)
    # Refuse overwrite before any downloads, expensive work or writes.
    if args.output.exists():
        parser.error("Choose a new output directory; training runs are immutable")

    import numpy as np
    import torch
    from sentence_transformers import CrossEncoder, SentenceTransformer
    from sklearn.feature_extraction.text import TfidfVectorizer
    from transformers import set_seed
    import wandb
    from antagonist_ml.catalog import CATALOG

    # Never fall back to CPU silently: the device is part of the comparison.
    if args.device == "cuda" and not torch.cuda.is_available():
        parser.error("--device cuda was requested but CUDA is not available")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    set_seed(SEED)
    random.seed(SEED)
    np.random.seed(SEED)
    torch.set_num_threads(4)
    corpus = Corpus()
    train, evaluate, excluded = prepare_rows(args.data, corpus, args.smoke)
    args.output.mkdir(parents=True, exist_ok=False)
    run_kind = "smoke" if args.smoke else "full"
    accelerator = torch.cuda.get_device_name(0) if args.device == "cuda" else None
    manifest = {
        "workflow": "reranker-vertex-ai-v1",
        "run_kind": run_kind,
        "status": "started",
        "source": {
            "copied_from": "experiments/harel/semantic-grounding-2026-10/train_reranker.py",
            "commit": "1e18617",
            "unchanged_import": "experiments/harel/semantic-grounding-2026-10/retrieval.py",
        },
        "code_sha256": {
            "train_reranker.py": hashlib.sha256((HERE / "train_reranker.py").read_bytes()).hexdigest(),
            "retrieval.py": hashlib.sha256((SOURCE / "retrieval.py").read_bytes()).hexdigest(),
        },
        "environment_lock_sha256": hashlib.sha256((HERE / "uv.lock").read_bytes()).hexdigest(),
        "image": args.image,
        "signature": {
            "input_sha256": {args.data.name: hashlib.sha256(args.data.read_bytes()).hexdigest()},
            "catalog_sha256": FINGERPRINT, "document_version": DOCUMENT_VERSION,
            "seed": SEED, "epochs": args.epochs, "learning_rate": 2e-5,
            "negative_count": 4, "max_length": 256, "cross_batch_size": 16,
            "excluded_training_negative_series": sorted(excluded),
        },
        "retrieval_compatibility": {
            "embedding_revision": CATALOG["embedding_revision"],
            "source": "pinned configs/catalog.yaml; no running RAG dependency",
        },
        "model_revisions": REVISIONS,
        "packages": {name: importlib.metadata.version(name) for name in [
            "torch", "sentence-transformers", "transformers", "datasets", "accelerate", "scikit-learn", "numpy", "wandb",
        ]},
        "device": args.device.upper(), "accelerator": accelerator, "torch_cuda": torch.version.cuda,
        "catalog_series": len(corpus.ids), "catalog_chunks": len(corpus.documents),
        "training_queries": len(train), "evaluation_queries": len(evaluate),
        "selection_policy": f"Fixed {args.epochs} epochs, seed 42; no evaluation-based selection or tuning",
        "limitations": [
            "Reused metadata-derived examples; not an independent natural-claim benchmark",
            "Evaluation candidates come from frozen MiniLM, not the production EmbeddingGemma index",
            "Smoke runs validate execution only; no model promotion or quality claim",
            "Exact original RTX 4070 CUDA weights are not promised on other hardware or builds",
            "Epoch/device comparison on development rows; not a basis for production model selection",
        ],
    }
    write_json(args.output / "manifest.json", manifest)
    # Project, group (WANDB_RUN_GROUP), entity and mode come from the environment.
    run = wandb.init(
        project=WANDB_PROJECT, name=args.output.name, job_type="train",
        tags=[run_kind, args.device, f"epochs-{args.epochs}"],
        config={**manifest["signature"], "run_kind": run_kind, "device": args.device, "accelerator": accelerator,
                "image": args.image, "code_sha256": manifest["code_sha256"], "packages": manifest["packages"]},
    )
    encoder = SentenceTransformer(BI_MODEL, revision=REVISIONS[BI_MODEL], device=args.device, local_files_only=args.local_files_only)
    encoder.max_seq_length = 256
    candidates, _, vectors = encode_predictions(encoder, corpus, evaluate, args.device)
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode")
    lexical = vectorizer.fit_transform(corpus.documents)
    _, pairs, audit = mine_pairs(train, corpus, encoder, vectors, vectorizer, lexical, excluded)
    del encoder
    write_jsonl(args.output / "training_negatives.jsonl", audit)
    cross = CrossEncoder(CROSS_MODEL, revision=REVISIONS[CROSS_MODEL], device=args.device, max_length=256, num_labels=1, local_files_only=args.local_files_only)
    before_parameters = parameter_hash(cross)
    before, _ = rerank(cross, corpus, evaluate, candidates, args.device, 5)
    history = train_crossencoder(cross, pairs, args.output / "crossencoder", args.device, args.epochs, smoke=args.smoke)
    after, _ = rerank(cross, corpus, evaluate, candidates, args.device, 5)
    after_parameters = parameter_hash(cross)
    if before_parameters == after_parameters:
        raise RuntimeError("Training did not change model parameters")
    evaluation = {
        "candidate_source": "frozen all-MiniLM-L6-v2; not production RAG",
        "before": metric_rows(evaluate, before), "after": metric_rows(evaluate, after),
        "run_kind": run_kind,
    }
    write_json(args.output / "evaluation.json", evaluation)
    write_jsonl(args.output / "evaluation.predictions.jsonl", [
        {"id": r["id"], "split": r["split"], "target": sorted(relevant(r)), "before": before[r["id"]], "after": after[r["id"]]}
        for r in evaluate
    ])
    weights = args.output / "crossencoder/model/model.safetensors"
    manifest.update({
        "status": "complete", "training_pairs": len(pairs), "training_seconds": history["seconds"],
        "parameter_hash_before": before_parameters, "parameter_hash_after": after_parameters,
        "trained_weights_sha256": {"crossencoder": hashlib.sha256(weights.read_bytes()).hexdigest()},
        "wandb": {"entity": run.entity, "project": run.project, "group": run.group, "run_id": run.id, "url": run.url},
    })
    write_json(args.output / "manifest.json", manifest)
    run.summary.update({
        "eval/before": evaluation["before"], "eval/after": evaluation["after"],
        "training_pairs": len(pairs), "training_seconds": history["seconds"],
        "trained_weights_sha256": manifest["trained_weights_sha256"]["crossencoder"],
    })
    artifact = wandb.Artifact(f"run-{run.id}", type="training-run", metadata={"run_kind": run_kind})
    for name in RUN_FILES:
        artifact.add_file(str(args.output / name), name=name)
    run.log_artifact(artifact)
    run.finish()
    print(json.dumps({"output": str(args.output), "run_kind": run_kind, "device": args.device, "epochs": args.epochs, "training_queries": len(train), "training_pairs": len(pairs), "weights_changed": True}), flush=True)


if __name__ == "__main__":
    main()

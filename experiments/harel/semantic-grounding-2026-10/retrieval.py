"""Reproducible catalog retrieval experiments; never changes the production index.

Train only on unambiguous training rows. All retrieval searches the full pinned
catalog; the current service baseline includes its exact-ID/reviewed-alias rules.
Models, raw predictions, training histories, and timings stay under --output.
"""

from __future__ import annotations

import argparse
from collections import defaultdict
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import random
import sys
import time

import numpy as np
import httpx
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from services.rag_api.catalog import FINGERPRINT, RECORDS  # noqa: E402
from services.rag_api.chunking import build_chunks, DOCUMENT_VERSION  # noqa: E402

SEED = 42
BI_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
CROSS_MODEL = "cross-encoder/ms-marco-MiniLM-L6-v2"


def read_rows(paths: list[Path]) -> list[dict]:
    rows = []
    for path in paths:
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            row["text"] = row.get("text", row.get("claim", ""))
            row["relevant_series_ids"] = row.get(
                "relevant_series_ids", row.get("series_ids", [row["series_id"]] if row.get("series_id") else [])
            )
            row.setdefault("split", "test")
            row.setdefault("source", {"kind": path.stem})
            row.setdefault("tags", [])
            row.setdefault("status", "answerable")
            row["dataset_file"] = path.name
            rows.append(row)
    if len({row["id"] for row in rows}) != len(rows):
        raise ValueError("Every row must have a unique ID across input files.")
    return rows


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def relevant(row: dict) -> set[str]:
    return set(row["relevant_series_ids"])


def synchronize(device: str) -> None:
    if device.startswith("cuda"):
        import torch

        torch.cuda.synchronize()


class Corpus:
    def __init__(self) -> None:
        self.ids = [record["id"] for record in RECORDS]
        self.positions = {series_id: index for index, series_id in enumerate(self.ids)}
        self.documents: list[str] = []
        self.chunk_positions: list[np.ndarray] = []
        for record in RECORDS:
            start = len(self.documents)
            self.documents.extend(build_chunks(record))
            self.chunk_positions.append(np.arange(start, len(self.documents)))

    def collapse(self, chunk_scores: np.ndarray, top_k: int = 20) -> list[dict]:
        best = [int(indices[np.argmax(chunk_scores[indices])]) for indices in self.chunk_positions]
        scores = chunk_scores[best]
        order = np.argsort(-scores, kind="stable")[:top_k]
        return [
            {"series_id": self.ids[index], "score": float(scores[index]), "chunk_index": best[index]}
            for index in order
        ]

    def positive_chunk(self, series_id: str, scores: np.ndarray) -> int:
        indices = self.chunk_positions[self.positions[series_id]]
        return int(indices[np.argmax(scores[indices])])


def metric_rows(rows: list[dict], predictions: dict[str, list[dict]]) -> dict:
    selected = [row for row in rows if relevant(row) and row["id"] in predictions]
    if not selected:
        return {"n": 0}
    top1, recalls, hits, reciprocal = [], [], [], []
    for row in selected:
        correct = relevant(row)
        ranked = [record["series_id"] for record in predictions[row["id"]]][:5]
        matched = correct.intersection(ranked)
        top1.append(bool(ranked and ranked[0] in correct))
        recalls.append(len(matched) / len(correct))
        hits.append(bool(matched))
        reciprocal.append(next((1 / (i + 1) for i, value in enumerate(ranked) if value in correct), 0))
    return {
        "n": len(selected),
        "top1_accuracy": float(np.mean(top1)),
        "recall_at_5": float(np.mean(recalls)),
        "hit_at_5": float(np.mean(hits)),
        "mrr_at_5": float(np.mean(reciprocal)),
    }


def summarize(rows: list[dict], predictions: dict[str, list[dict]]) -> dict:
    answerable = [row for row in rows if row["status"] == "answerable" and len(relevant(row)) == 1]
    groups = defaultdict(list)
    for row in rows:
        source = row["source"].get("kind", "unknown") if isinstance(row["source"], dict) else row["source"]
        groups[f"split:{row['split']}"].append(row)
        groups[f"family:{row.get('family', 'unknown')}"].append(row)
        groups[f"source:{source}"].append(row)
        groups[f"status:{row['status']}"].append(row)
        groups[f"file:{row['dataset_file']}"].append(row)
        for tag in row["tags"]:
            groups[f"tag:{tag}"].append(row)
        if row["split"] not in {"train", "validation"} and row["status"] == "answerable" and len(relevant(row)) == 1:
            groups[f"test_source:{source}"].append(row)
            groups[f"test_family:{row.get('family', 'unknown')}"].append(row)
            groups[f"test_file:{row['dataset_file']}"].append(row)
            for tag in row["tags"]:
                groups[f"test_tag:{tag}"].append(row)
    return {
        "answerable": metric_rows(answerable, predictions),
        "test_answerable": metric_rows([row for row in answerable if row["split"] not in {"train", "validation"}], predictions),
        "validation_answerable": metric_rows([row for row in answerable if row["split"] == "validation"], predictions),
        "all_labeled": metric_rows(rows, predictions),
        "multiple_relevant_ids": metric_rows([row for row in rows if len(relevant(row)) > 1], predictions),
        "groups": {name: metric_rows(values, predictions) for name, values in sorted(groups.items())},
    }


def save_predictions(output: Path, name: str, rows: list[dict], predictions: dict, timings: list[float], note: str) -> dict:
    records = []
    for row in rows:
        if row["id"] not in predictions:
            continue
        records.append({
            "id": row["id"], "text": row["text"], "split": row["split"],
            "family": row.get("family"), "status": row["status"],
            "source": row["source"], "tags": row["tags"],
            "relevant_series_ids": row["relevant_series_ids"],
            "ranking": predictions[row["id"]],
        })
    write_jsonl(output / f"{name}.predictions.jsonl", records)
    result = summarize(rows, predictions)
    result["latency"] = {
        "n": len(timings),
        "p50_ms": float(np.percentile(timings, 50)) if timings else None,
        "p95_ms": float(np.percentile(timings, 95)) if timings else None,
        "note": note,
    }
    write_json(output / f"{name}.metrics.json", result)
    print(name, json.dumps(result["answerable"]), flush=True)
    return result


def service_predictions(rows: list[dict], rag_url: str, output: Path, *, semantic_only: bool = False) -> tuple[dict, list[float], dict]:
    """The existing server searches its full 1,000-series persistent index."""
    session = httpx.Client()
    response = session.get(f"{rag_url}/ready", timeout=60)
    response.raise_for_status()
    ready = response.json()
    if ready.get("count") != len(RECORDS) or ready.get("catalog_fingerprint") != FINGERPRINT:
        raise ValueError("The current RAG service is not ready with this exact catalog.")
    cache_path = output / f"rag-{'semantic' if semantic_only else 'current'}.cache.jsonl"
    fingerprint = hashlib.sha256(json.dumps(ready, sort_keys=True).encode()).hexdigest()
    cached = {}
    if cache_path.exists():
        for line in cache_path.read_text(encoding="utf-8").splitlines():
            item = json.loads(line)
            if item.get("fingerprint") == fingerprint:
                cached[item["text"]] = item
    predictions, timings = {}, []
    with cache_path.open("a", encoding="utf-8") as handle:
        for index, row in enumerate(rows):
            if row["text"] not in cached:
                started = time.perf_counter()
                response = session.post(
                    f"{rag_url}/search",
                    json={"query": row["text"], "top_k": 20, "semantic_only": semantic_only}, timeout=120,
                )
                response.raise_for_status()
                item = {
                    "text": row["text"], "fingerprint": fingerprint,
                    "elapsed_ms": (time.perf_counter() - started) * 1000,
                    "ranking": [{"series_id": hit["id"], "score": -float(hit["distance"]),
                                 "document": hit["document"], "match_type": hit["match_type"]}
                                for hit in response.json()],
                }
                cached[row["text"]] = item
                handle.write(json.dumps(item, ensure_ascii=False) + "\n")
                handle.flush()
            item = cached[row["text"]]
            predictions[row["id"]] = item["ranking"]
            timings.append(item["elapsed_ms"])
            if (index + 1) % 50 == 0:
                print(f"RAG baseline {index + 1}/{len(rows)}", flush=True)
    session.close()
    return predictions, timings, ready


def encode_predictions(model, corpus: Corpus, rows: list[dict], device: str) -> tuple[dict, list[float], np.ndarray]:
    vectors = model.encode(corpus.documents, batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    queries = model.encode([row["text"] for row in rows], batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    predictions = {row["id"]: corpus.collapse(query @ vectors.T) for row, query in zip(rows, queries)}
    timings = []
    # Single-query warm timing, including encoding and exact full-catalog scoring.
    benchmark = rows[: min(50, len(rows))]
    for row in benchmark:
        synchronize(device)
        started = time.perf_counter()
        query = model.encode([row["text"]], normalize_embeddings=True, show_progress_bar=False)[0]
        corpus.collapse(query @ vectors.T)
        synchronize(device)
        timings.append((time.perf_counter() - started) * 1000)
    return predictions, timings, vectors


def mine_pairs(train: list[dict], corpus: Corpus, model, vectors: np.ndarray, vectorizer, lexical_matrix, excluded: set[str]) -> tuple[list[dict], list[dict], list[dict]]:
    queries = model.encode([row["text"] for row in train], batch_size=64, normalize_embeddings=True, show_progress_bar=False)
    contrastive, pairs, audit = [], [], []
    for row, query in zip(train, queries):
        scores = query @ vectors.T
        lexical_scores = (vectorizer.transform([row["text"]]) @ lexical_matrix.T).toarray()[0]
        dense_rank = corpus.collapse(scores, top_k=len(corpus.ids))
        lexical_rank = corpus.collapse(lexical_scores, top_k=len(corpus.ids))
        positive = next(iter(relevant(row)))
        positive_chunk = corpus.positive_chunk(positive, scores)
        negative_ids, negative_chunks = [], []
        # Interleave lexical and semantic hard negatives; no validation/test queries.
        for first, second in zip(dense_rank, lexical_rank):
            for hit in (first, second):
                series_id = hit["series_id"]
                if series_id not in relevant(row) and series_id not in excluded and series_id not in negative_ids:
                    negative_ids.append(series_id)
                    negative_chunks.append(hit["chunk_index"])
                if len(negative_ids) == 4:
                    break
            if len(negative_ids) == 4:
                break
        if len(negative_ids) < 4:
            raise ValueError("Fewer than four permitted hard negatives.")
        entry = {"anchor": row["text"], "positive": corpus.documents[positive_chunk]}
        entry.update({f"negative_{i}": corpus.documents[chunk] for i, chunk in enumerate(negative_chunks)})
        contrastive.append(entry)
        pairs.append({"query": row["text"], "document": corpus.documents[positive_chunk], "label": 1.0})
        pairs.extend({"query": row["text"], "document": corpus.documents[chunk], "label": 0.0} for chunk in negative_chunks)
        audit.append({"id": row["id"], "positive": positive, "positive_chunk": positive_chunk, "negative_ids": negative_ids, "negative_chunks": negative_chunks})
    return contrastive, pairs, audit


def train_biencoder(model, training: list[dict], output: Path, device: str) -> dict:
    from datasets import Dataset
    from sentence_transformers import SentenceTransformerTrainer, SentenceTransformerTrainingArguments
    from sentence_transformers.sentence_transformer.losses import MultipleNegativesRankingLoss
    from sentence_transformers.sentence_transformer.training_args import BatchSamplers

    args = SentenceTransformerTrainingArguments(
        output_dir=str(output / "checkpoints"), num_train_epochs=3,
        per_device_train_batch_size=8, learning_rate=2e-5, warmup_ratio=0.1,
        batch_sampler=BatchSamplers.NO_DUPLICATES, save_strategy="no",
        logging_steps=20, report_to=[], seed=SEED, data_seed=SEED,
        fp16=device.startswith("cuda"), dataloader_num_workers=0,
    )
    trainer = SentenceTransformerTrainer(model=model, args=args, train_dataset=Dataset.from_list(training), loss=MultipleNegativesRankingLoss(model))
    started = time.perf_counter()
    result = trainer.train()
    model.save_pretrained(str(output / "model"))
    history = {"seconds": time.perf_counter() - started, "metrics": result.metrics, "history": trainer.state.log_history}
    write_json(output / "training.json", history)
    return history


def train_crossencoder(model, training: list[dict], output: Path, device: str) -> dict:
    import torch
    from datasets import Dataset
    from sentence_transformers.cross_encoder import CrossEncoderTrainer, CrossEncoderTrainingArguments
    from sentence_transformers.cross_encoder.losses import BinaryCrossEntropyLoss

    args = CrossEncoderTrainingArguments(
        output_dir=str(output / "checkpoints"), num_train_epochs=3,
        per_device_train_batch_size=16, learning_rate=2e-5, warmup_ratio=0.1,
        save_strategy="no", logging_steps=30, report_to=[], seed=SEED, data_seed=SEED,
        fp16=device.startswith("cuda"), dataloader_num_workers=0,
    )
    loss = BinaryCrossEntropyLoss(model, pos_weight=torch.tensor(4.0, device=device))
    trainer = CrossEncoderTrainer(model=model, args=args, train_dataset=Dataset.from_list(training), loss=loss)
    started = time.perf_counter()
    result = trainer.train()
    model.save_pretrained(str(output / "model"))
    history = {"seconds": time.perf_counter() - started, "metrics": result.metrics, "history": trainer.state.log_history}
    write_json(output / "training.json", history)
    return history


def rerank(model, corpus: Corpus, rows: list[dict], candidates: dict, device: str, top_k: int) -> tuple[dict, list[float]]:
    predictions, timings = {}, []
    for row in rows:
        if row["id"] not in candidates:
            continue
        selected = candidates[row["id"]][:top_k]
        pairs = [[row["text"], hit.get("document") or corpus.documents[hit["chunk_index"]]] for hit in selected]
        synchronize(device)
        started = time.perf_counter()
        scores = np.asarray(model.predict(pairs, batch_size=32, show_progress_bar=False)).reshape(-1)
        synchronize(device)
        timings.append((time.perf_counter() - started) * 1000)
        order = np.argsort(-scores, kind="stable")
        predictions[row["id"]] = [{"series_id": selected[i]["series_id"], "score": float(scores[i])} for i in order]
    return predictions, timings


def fuse(first: dict, second: dict, top_k: int = 20) -> dict:
    result = {}
    for key in first.keys() & second.keys():
        scores, candidates = defaultdict(float), {}
        for ranking in (first[key], second[key]):
            for rank, hit in enumerate(ranking):
                scores[hit["series_id"]] += 1 / (60 + rank + 1)
                candidates.setdefault(hit["series_id"], hit)
        order = sorted(scores, key=lambda item: (-scores[item], item))[:top_k]
        result[key] = [{**candidates[series_id], "score": scores[series_id]} for series_id in order]
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, nargs="+", required=True)
    parser.add_argument("--eval-data", type=Path, nargs="*", default=[])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    parser.add_argument("--device", default="cuda")
    parser.add_argument("--skip-rag", action="store_true", help="Diagnostic only: omit actual current service baseline.")
    parser.add_argument("--resume", action="store_true", help="Reuse saved models only when input hashes and fixed settings match.")
    parser.add_argument("--cpu-benchmark", action="store_true", help="Also time saved trained models on CPU for deployment comparison.")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("WANDB_DISABLED", "true")
    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    import torch
    from huggingface_hub import model_info
    from sentence_transformers import CrossEncoder, SentenceTransformer
    from transformers import set_seed

    set_seed(SEED)
    random.seed(SEED)
    np.random.seed(SEED)
    torch.set_num_threads(4)
    if args.device.startswith("cuda") and not torch.cuda.is_available():
        raise RuntimeError("CUDA requested but unavailable. Choose --device cpu explicitly.")
    all_rows = read_rows(args.data + args.eval_data)
    train = [row for row in all_rows if row["split"] == "train" and row["status"] == "answerable" and len(relevant(row)) == 1]
    evaluate = [row for row in all_rows if row["split"] != "train" and relevant(row)]
    if not train or not evaluate:
        raise ValueError("Both unambiguous training rows and held-out evaluation rows are required.")
    train_texts = {" ".join(row["text"].casefold().split()) for row in train}
    evaluation_texts = {" ".join(row["text"].casefold().split()) for row in evaluate}
    if train_texts & evaluation_texts:
        raise ValueError("An evaluation query exactly duplicates training text.")
    corpus = Corpus()
    for row in all_rows:
        missing = relevant(row) - set(corpus.ids)
        if missing:
            raise ValueError(f"{row['id']} references series outside the pinned catalog: {missing}")
    excluded = set().union(*(relevant(row) for row in all_rows if "unseen_family" in row["tags"]))
    for path in args.data:
        data_manifest = path.parent / "manifest.json"
        if data_manifest.exists():
            excluded.update(json.loads(data_manifest.read_text(encoding="utf-8")).get("heldout_catalog_series_ids", []))
    if excluded & set().union(*(relevant(row) for row in train)):
        raise ValueError("An unseen-family positive appears in training.")
    signature = {
        "input_sha256": {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in args.data},
        "catalog_sha256": FINGERPRINT, "document_version": DOCUMENT_VERSION,
        "seed": SEED, "epochs": 3, "learning_rate": 2e-5, "negative_count": 4,
        "max_length": 256, "bi_batch_size": 8, "cross_batch_size": 16,
        "excluded_training_negative_series": sorted(excluded),
    }
    manifest_path = args.output / "manifest.json"
    old = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    if args.resume and old and old["signature"] != signature:
        raise ValueError("Resume refused: input data or training configuration changed.")
    revisions = old.get("model_revisions") if args.resume and old else {
        BI_MODEL: model_info(BI_MODEL).sha, CROSS_MODEL: model_info(CROSS_MODEL).sha,
    }
    manifest = {
        "signature": signature, "model_revisions": revisions,
        "evaluation_input_sha256": {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in args.eval_data},
        "packages": {name: importlib.metadata.version(name) for name in ["sentence-transformers", "transformers", "torch", "datasets", "accelerate", "scikit-learn", "numpy"]},
        "device": torch.cuda.get_device_name(0) if args.device.startswith("cuda") else "CPU",
        "catalog_series": len(corpus.ids), "catalog_chunks": len(corpus.documents),
        "training_queries": len(train), "evaluation_queries": len(evaluate),
        "heldout_series_excluded_from_training_negatives": sorted(excluded),
        "selection_policy": "Fixed three epochs, seed 42; validation reported, no test tuning.",
        "limitations": ["Agent-generated labels are not independent human validation.", "Cross-encoder output is a ranking score, not a calibrated correctness probability.", "Candidate rerankers cannot recover an absent relevant series.", "Latency excludes model startup and document-index construction."],
    }
    write_json(manifest_path, manifest)
    print(json.dumps({key: manifest[key] for key in ["device", "catalog_series", "catalog_chunks", "training_queries", "evaluation_queries"]}), flush=True)
    results = {}
    vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode")
    lexical_matrix = vectorizer.fit_transform(corpus.documents)
    lexical, timings = {}, []
    for row in evaluate:
        started = time.perf_counter()
        scores = (vectorizer.transform([row["text"]]) @ lexical_matrix.T).toarray()[0]
        lexical[row["id"]] = corpus.collapse(scores)
        timings.append((time.perf_counter() - started) * 1000)
    results["tfidf"] = save_predictions(args.output, "tfidf", evaluate, lexical, timings, "Single-query CPU scoring of every catalog chunk; index construction excluded.")

    bi = SentenceTransformer(BI_MODEL, revision=revisions[BI_MODEL], device=args.device)
    bi.max_seq_length = 256
    untuned, timings, vectors = encode_predictions(bi, corpus, evaluate, args.device)
    results["minilm_untuned"] = save_predictions(args.output, "minilm_untuned", evaluate, untuned, timings, "Warm single-query encoder plus exact full-catalog scoring; first 50 evaluation rows.")
    contrastive, pairs, audit = mine_pairs(train, corpus, bi, vectors, vectorizer, lexical_matrix, excluded)
    write_jsonl(args.output / "training_negatives.jsonl", audit)
    if args.resume and (args.output / "biencoder/model").exists():
        del bi
        bi = SentenceTransformer(str(args.output / "biencoder/model"), device=args.device)
    else:
        train_biencoder(bi, contrastive, args.output / "biencoder", args.device)
    tuned, timings, _ = encode_predictions(bi, corpus, evaluate, args.device)
    results["minilm_finetuned"] = save_predictions(args.output, "minilm_finetuned", evaluate, tuned, timings, "Warm single-query encoder plus exact full-catalog scoring; first 50 evaluation rows.")
    hybrid = fuse(lexical, tuned)
    results["tfidf_minilm_fusion"] = save_predictions(args.output, "tfidf_minilm_fusion", evaluate, hybrid, [], "Reciprocal rank fusion, fixed k=60. Combined encoder/lexical latency not measured separately.")
    del bi
    if args.device.startswith("cuda"):
        torch.cuda.empty_cache()

    service_rows = [row for row in evaluate if row["split"] != "validation"]
    current = None
    if not args.skip_rag:
        current, timings, ready = service_predictions(service_rows, args.rag_url, args.output)
        manifest["current_rag_service"] = ready
        results["current_rag"] = save_predictions(args.output, "current_rag", service_rows, current, timings, "Existing local RAG service over HTTP, full 1,000-series chunk index and reviewed rules; includes service compute/network; cached original timings on resume.")
        semantic, timings, _ = service_predictions(service_rows, args.rag_url, args.output, semantic_only=True)
        results["current_rag_semantic_only"] = save_predictions(args.output, "current_rag_semantic_only", service_rows, semantic, timings, "Same production encoder/index with exact-ID and alias rules disabled, over HTTP.")

    cross = CrossEncoder(CROSS_MODEL, revision=revisions[CROSS_MODEL], device=args.device, max_length=256, num_labels=1)
    candidate_sets = {"minilm_top5": (untuned, 5), "fusion_top20": (hybrid, 20)}
    if current is not None:
        candidate_sets["current_rag_top5"] = (current, 5)
    for name, (candidates, top_k) in candidate_sets.items():
        predictions, timings = rerank(cross, corpus, evaluate, candidates, args.device, top_k)
        key = f"pretrained_cross_{name}"
        results[key] = save_predictions(args.output, key, evaluate, predictions, timings, f"Reranker-only latency for {top_k} candidates on selected device; retrieval cost excluded.")
    if args.resume and (args.output / "crossencoder/model").exists():
        del cross
        cross = CrossEncoder(str(args.output / "crossencoder/model"), device=args.device, max_length=256)
    else:
        train_crossencoder(cross, pairs, args.output / "crossencoder", args.device)
    for name, (candidates, top_k) in candidate_sets.items():
        predictions, timings = rerank(cross, corpus, evaluate, candidates, args.device, top_k)
        key = f"finetuned_cross_{name}"
        results[key] = save_predictions(args.output, key, evaluate, predictions, timings, f"Reranker-only latency for {top_k} candidates on selected device; retrieval cost excluded.")
    manifest["trained_weights_sha256"] = {
        name: hashlib.sha256((args.output / name / "model/model.safetensors").read_bytes()).hexdigest()
        for name in ("biencoder", "crossencoder")
    }
    write_json(manifest_path, manifest)
    write_json(args.output / "summary.json", results)
    if args.cpu_benchmark:
        del cross
        if args.device.startswith("cuda"):
            torch.cuda.empty_cache()
        benchmark = service_rows[:50]
        cpu_bi = SentenceTransformer(str(args.output / "biencoder/model"), device="cpu")
        _, bi_timings, _ = encode_predictions(cpu_bi, corpus, benchmark, "cpu")
        del cpu_bi
        cpu_cross = CrossEncoder(str(args.output / "crossencoder/model"), device="cpu", max_length=256)
        cpu_candidates = current if current is not None else untuned
        _, cross_timings = rerank(cpu_cross, corpus, benchmark, cpu_candidates, "cpu", 5)
        write_json(args.output / "cpu_benchmark.json", {
            "torch_threads": torch.get_num_threads(), "query_ids": [row["id"] for row in benchmark],
            "note": "Warm single-query inference, model startup/index building excluded. RAG HTTP server has its own thread settings; timings are descriptive, not a controlled hardware speedup.",
            "finetuned_biencoder": {"p50_ms": float(np.percentile(bi_timings, 50)), "p95_ms": float(np.percentile(bi_timings, 95))},
            "finetuned_crossencoder_top5": {"p50_ms": float(np.percentile(cross_timings, 50)), "p95_ms": float(np.percentile(cross_timings, 95))},
        })


if __name__ == "__main__":
    main()

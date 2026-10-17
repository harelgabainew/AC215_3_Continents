"""Sensitivity check: frozen models, official excerpts plus supplied source context.

No labels, series IDs, structured source readings, or verdicts enter the query.
This intentionally does not replace the text-only primary evaluation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from retrieval import (
    BI_MODEL, CROSS_MODEL, Corpus, encode_predictions, read_rows, relevant, rerank,
    save_predictions, service_predictions, write_json, write_jsonl,
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--model-dir", type=Path, required=True)
    parser.add_argument("--rag-url", default="http://127.0.0.1:8001")
    parser.add_argument("--device", default="cpu")
    args = parser.parse_args()
    from sentence_transformers import CrossEncoder, SentenceTransformer
    import torch

    torch.set_num_threads(4)
    output = args.model_dir / "official-context"
    output.mkdir(parents=True, exist_ok=True)
    original = read_rows([args.data])
    rows, skipped = [], []
    for original_row in original:
        context = original_row.get("source", {}).get("context")
        if not context or not relevant(original_row):
            skipped.append(original_row["id"])
            continue
        row = {**original_row, "source": {**original_row["source"], "kind": "official_release_excerpt_with_context"}}
        row["id"] += "-with-context"
        row["text"] += "\nContext: " + context
        row["dataset_file"] = "official_context.jsonl"
        rows.append(row)
    write_jsonl(output / "input_rows.jsonl", rows)
    manifest = json.loads((args.model_dir / "manifest.json").read_text(encoding="utf-8"))
    write_json(output / "manifest.json", {
        "source_sha256": hashlib.sha256(args.data.read_bytes()).hexdigest(),
        "model_revisions": manifest["model_revisions"],
        "trained_weights_sha256": manifest["trained_weights_sha256"],
        "training_signature": manifest["signature"],
        "query_construction": "Original excerpt + newline + Context: + source.context. No source_reading, labels, relevant IDs, or reason.",
        "skipped_ids": skipped,
        "caveat": "Context is an agent-written summary of the official article setting; excerpts are source-authored. This is a small sensitivity check, not representative real-user validation.",
    })
    corpus, results = Corpus(), {}
    current, timings, _ = service_predictions(rows, args.rag_url, output)
    results["current_rag"] = save_predictions(output, "current_rag", rows, current, timings, "Shared local RAG service; descriptive timings only.")
    for name, model_path, revision in [
        ("minilm_untuned", BI_MODEL, manifest["model_revisions"][BI_MODEL]),
        ("minilm_finetuned", str(args.model_dir / "biencoder/model"), None),
    ]:
        model = SentenceTransformer(model_path, revision=revision, device=args.device)
        model.max_seq_length = 256
        predictions, timings, _ = encode_predictions(model, corpus, rows, args.device)
        results[name] = save_predictions(output, name, rows, predictions, timings, "Context sensitivity evaluation, not a controlled latency comparison.")
        del model
    for name, model_path, revision in [
        ("pretrained_cross_current_rag_top5", CROSS_MODEL, manifest["model_revisions"][CROSS_MODEL]),
        ("finetuned_cross_current_rag_top5", str(args.model_dir / "crossencoder/model"), None),
    ]:
        model = CrossEncoder(model_path, revision=revision, device=args.device, max_length=256)
        predictions, timings = rerank(model, corpus, rows, current, args.device, 5)
        results[name] = save_predictions(output, name, rows, predictions, timings, "Reranker only, supplied source context, descriptive timings.")
        del model
    write_json(output / "summary.json", results)


if __name__ == "__main__":
    main()

"""Audit frozen experiment artifacts and export small, versionable provenance.

Run after retrieval.py and understanding.py have produced their local artifacts.
This script reads data/models and writes only results/audit.json and
results/training-provenance.json. Known dataset limitations are reported, not fixed.
When neural artifacts exist, PyTorch/Transformers verify encoder hashes on CPU
against the locally cached, pinned pretrained model; no download or training occurs.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def read_rows(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def main() -> None:
    retrieval_dir = HERE / "runs/retrieval"
    understanding_dir = HERE / "runs/understanding"
    retrieval_manifest = read_json(retrieval_dir / "manifest.json")
    context_manifest = read_json(retrieval_dir / "official-context/manifest.json")
    selection = read_json(understanding_dir / "selection.json")
    dataset_manifest = read_json(HERE / "data/manifest.json")
    checked_hashes = []

    def check_hash(path: Path, expected: str, source: str) -> None:
        actual = sha256(path)
        checked_hashes.append({
            "path": path.relative_to(ROOT).as_posix(), "expected": expected,
            "actual": actual, "matches": actual == expected, "reference": source,
        })

    check_hash(ROOT / "configs/fred_catalog.json", retrieval_manifest["signature"]["catalog_sha256"], "retrieval frozen manifest")
    for group in (retrieval_manifest["signature"]["input_sha256"], retrieval_manifest["evaluation_input_sha256"]):
        for path, expected in group.items():
            check_hash(ROOT / Path(path.replace("\\", "/")), expected, "retrieval frozen manifest")
    check_hash(HERE / "data/development.jsonl", dataset_manifest["development_sha256"], "dataset frozen manifest")
    check_hash(HERE / "data/development.jsonl", selection["data_sha256"], "understanding frozen selection")
    for name, expected in retrieval_manifest["trained_weights_sha256"].items():
        check_hash(retrieval_dir / name / "model/model.safetensors", expected, "retrieval frozen manifest")
    for name, expected in context_manifest["trained_weights_sha256"].items():
        check_hash(retrieval_dir / name / "model/model.safetensors", expected, "official context frozen manifest")
    check_hash(understanding_dir / "understanding.joblib", selection["model_sha256"], "understanding frozen selection")
    neural_dir = HERE / "runs/understanding-neural"
    neural_audit, neural_provenance = None, None
    if (neural_dir / "selection.json").exists():
        import torch
        from transformers import AutoModel

        neural_selection = read_json(neural_dir / "selection.json")
        check_hash(HERE / "data/development.jsonl", neural_selection["data_sha256"], "neural understanding frozen selection")
        check_hash(neural_dir / "model.pt", neural_selection["model_sha256"], "neural understanding frozen selection")
        check_hash(HERE / "understanding_neural.py", neural_selection["code_sha256"], "neural understanding frozen training code")

        def encoder_digest(items) -> str:
            digest = hashlib.sha256()
            for name, tensor in items:
                digest.update(name.encode())
                digest.update(tensor.detach().cpu().contiguous().numpy().tobytes())
            return digest.hexdigest()

        saved = torch.load(neural_dir / "model.pt", map_location="cpu", weights_only=True)
        after = encoder_digest((name.removeprefix("encoder."), value) for name, value in saved.items() if name.startswith("encoder."))
        pretrained = AutoModel.from_pretrained(neural_selection["model"], revision=neural_selection["revision"], local_files_only=True)
        before = encoder_digest(pretrained.state_dict().items())
        del pretrained, saved
        neural_audit = {
            "encoder_before_actual_sha256": before,
            "encoder_after_actual_sha256": after,
            "before_matches_frozen_selection": before == neural_selection["encoder_before_sha256"],
            "after_matches_frozen_selection": after == neural_selection["encoder_after_sha256"],
            "encoder_weights_changed": before != after,
            "source_review": {
                "learned_input": "Tokenizer receives text only; date decoding additionally uses text/reference_date/time_zone. Training labels are built from train rows; epoch and threshold selection use validation rows.",
                "gold_diagnostics": "predict also returns token_gold from annotations. Source review found this value is consumed only by evaluation metrics, never learned_spec, status probabilities, date decoding, or guards.",
                "limitation": "The architecture experiment was proposed after classical external scores were known; reused external sets are exploratory, not fresh independent confirmation.",
            },
            "recorded_label_removal_invariance_check": read_json(neural_dir / "inference-audit.json"),
        }
        neural_provenance = {
            "selection": neural_selection,
            "history": read_json(neural_dir / "history.json"),
            "protocol": read_json(neural_dir / "protocol.json"),
        }

    development = read_rows(HERE / "data/development.jsonl")
    train = [row for row in development if row["split"] == "train"]
    train_texts = {normalize(row["text"]) for row in train}
    overlap = {}
    for filename in ("challenge.jsonl", "golden.jsonl", "official_releases.jsonl"):
        rows = read_rows(HERE / "data" / filename)
        matches = [row["id"] for row in rows if normalize(row["text"]) in train_texts]
        overlap[filename] = {"rows": len(rows), "matching_train_text_ids": matches}
    development_overlap = {
        split: [row["id"] for row in development if row["split"] == split and normalize(row["text"]) in train_texts]
        for split in ("validation", "test")
    }

    negatives = read_rows(retrieval_dir / "training_negatives.jsonl")
    heldout_ids = set(dataset_manifest["heldout_catalog_series_ids"])
    positive_collision = [row["id"] for row in negatives if row["positive"] in row["negative_ids"]]
    duplicate_negatives = [row["id"] for row in negatives if len(row["negative_ids"]) != 4 or len(set(row["negative_ids"])) != 4]
    heldout_collision = [row["id"] for row in negatives if ({row["positive"]} | set(row["negative_ids"])) & heldout_ids]
    train_ids = {row["id"] for row in train}
    nontrain_negatives = [row["id"] for row in negatives if row["id"] not in train_ids]

    current = {row["id"]: row for row in read_rows(retrieval_dir / "current_rag.predictions.jsonl")}
    candidate_audits = {}
    for name in ("pretrained_cross_current_rag_top5", "finetuned_cross_current_rag_top5"):
        reranked = read_rows(retrieval_dir / f"{name}.predictions.jsonl")
        mismatches = []
        for row in reranked:
            expected = [hit["series_id"] for hit in current[row["id"]]["ranking"][:5]]
            actual = [hit["series_id"] for hit in row["ranking"]]
            if len(actual) != len(set(actual)) or set(actual) != set(expected):
                mismatches.append(row["id"])
        candidate_audits[name] = {"rows": len(reranked), "candidate_set_mismatch_ids": mismatches}

    catalog = {row["id"]: row for row in read_json(ROOT / "configs/fred_catalog.json")["series"]}
    coverage_conflicts = []
    for row in development:
        spec = row.get("spec")
        if row["status"] != "answerable" or not spec:
            continue
        metadata = catalog[spec["series_id"]]
        outside = {
            key: spec[key] for key in ("period_a", "period_b")
            if spec.get(key) and not metadata["observation_start"] <= spec[key] <= metadata["observation_end"]
        }
        if outside:
            coverage_conflicts.append({
                "id": row["id"], "split": row["split"], "series_id": spec["series_id"],
                "outside_periods": outside,
                "metadata_coverage": [metadata["observation_start"], metadata["observation_end"]],
            })

    def date_pairs(split: str) -> set[tuple[str, str, str]]:
        return {
            (row["spec"]["series_id"], row["spec"]["period_a"], row["spec"]["period_b"])
            for row in development if row["split"] == split and row.get("spec")
        }

    train_pairs, test_pairs = date_pairs("train"), date_pairs("test")
    shared_pairs = train_pairs & test_pairs
    integrity_passed = (
        all(row["matches"] for row in checked_hashes)
        and not any(row["matching_train_text_ids"] for row in overlap.values())
        and not any(development_overlap.values())
        and not any((positive_collision, duplicate_negatives, heldout_collision, nontrain_negatives))
        and not any(row["candidate_set_mismatch_ids"] for row in candidate_audits.values())
        and (neural_audit is None or all(neural_audit[key] for key in (
            "before_matches_frozen_selection", "after_matches_frozen_selection", "encoder_weights_changed"
        )))
    )
    audit = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "integrity_checks_passed": integrity_passed,
        "hash_checks": checked_hashes,
        "normalized_text_overlap": {
            "normalization": "Unicode casefold and collapse whitespace; exact-match audit, not semantic near-duplicate detection.",
            "external": overlap, "development": development_overlap,
        },
        "hard_negatives": {
            "training_queries": len(negatives), "heldout_catalog_series": len(heldout_ids),
            "positive_collision_ids": positive_collision, "duplicate_or_wrong_count_ids": duplicate_negatives,
            "heldout_family_collision_ids": heldout_collision, "nontraining_query_ids": nontrain_negatives,
        },
        "current_top5_reranking": candidate_audits,
        "neural_understanding": neural_audit,
        "known_dataset_limitations": {
            "coverage": {
                "conflict_rows": len(coverage_conflicts),
                "counts_by_split": dict(Counter(row["split"] for row in coverage_conflicts)),
                "rows": coverage_conflicts,
                "interpretation": "Answerable labels mean linguistically specified, but these requested dates exceed pinned metadata coverage. This is not proof of current provider availability. Frozen rows were not changed.",
            },
            "observation_pair_overlap": {
                "key": ["series_id", "period_a", "period_b"],
                "train_pairs": len(train_pairs), "test_pairs": len(test_pairs),
                "shared_pairs": len(shared_pairs), "shared_fraction": len(shared_pairs) / len(test_pairs),
                "test_unique_series": len({row[0] for row in test_pairs}),
                "shared_unique_series": len({row[0] for row in shared_pairs}),
                "interpretation": "Most template-test observation pairs also occur in training. Disjoint wording templates are not an independent temporal-data split; avoid interpreting template scores as natural-claim or unseen-observation generalization.",
            },
        },
    }
    provenance = {
        "retrieval": {
            "manifest": retrieval_manifest,
            "biencoder_training": read_json(retrieval_dir / "biencoder/training.json"),
            "crossencoder_training": read_json(retrieval_dir / "crossencoder/training.json"),
        },
        "understanding_selection": selection,
        "neural_understanding": neural_provenance,
        "official_context_condition": context_manifest,
        "current_code_sha256": {name: sha256(HERE / name) for name in ("retrieval.py", "official_context.py", "understanding.py", "audit.py")},
        "note": "Compact frozen training/selection records and weight hashes only. Large weights and raw predictions remain local under ignored runs/. Code hashes describe the current reviewable scripts; historical training-code hash is separately retained in understanding_selection.",
    }
    results = HERE / "results"
    results.mkdir(exist_ok=True)
    for name, value in (("audit.json", audit), ("training-provenance.json", provenance)):
        (results / name).write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "integrity_checks_passed": integrity_passed, "coverage_conflict_rows": len(coverage_conflicts),
        "shared_date_pairs": len(shared_pairs), "test_date_pairs": len(test_pairs),
    }))
    if not integrity_passed:
        raise SystemExit("Integrity audit failed; inspect results/audit.json. Frozen data/models were not changed.")


if __name__ == "__main__":
    main()

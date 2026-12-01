"""Bounded CPU reranking with rule priority and explicit failure fallback."""

import hashlib
import json
import logging
import math
import os
from collections import Counter
from pathlib import Path
from threading import Lock
from time import perf_counter

from services.rag_api.catalog import RERANKER_CATALOG_FINGERPRINT
from services.rag_api.chunking import DOCUMENT_VERSION
from services.rag_api.ranking_policy import POLICY_VERSION, dollar_mismatch_penalties
from services.rag_api.reranker_documents import (
    COMPATIBILITY_POLICY,
    LEGACY_VERSION,
    scoring_document,
)

LOGGER = logging.getLogger("uvicorn.error.reranker")
PROTECTED = {"exact_id", "reviewed_alias"}


def validate_artifact(path: Path, embedding_revision: str):
    manifest = json.loads((path / "manifest.json").read_text(encoding="utf-8"))
    expected = {
        "artifact_schema": 1, "task": "series_reranker",
        "catalog_fingerprint": RERANKER_CATALOG_FINGERPRINT,
        "document_version": manifest.get("document_version") if manifest.get("document_version") in {DOCUMENT_VERSION, LEGACY_VERSION} else DOCUMENT_VERSION,
        "embedding_revision": embedding_revision,
        "max_length": 256, "max_candidates": 5,
        "ranking_policy": "preserve-rule-matches-v1",
    }
    if any(manifest.get(key) != value for key, value in expected.items()):
        raise ValueError("Incompatible reranker manifest")
    files = manifest.get("files")
    required = {"config.json", "model.safetensors", "tokenizer.json", "tokenizer_config.json"}
    if not isinstance(files, dict) or not required.issubset(files):
        raise ValueError("Incomplete reranker manifest")
    for name, expected_hash in files.items():
        if not isinstance(name, str) or Path(name).name != name or name in {".", ".."} or "\\" in name:
            raise ValueError("Invalid artifact filename")
        file = path / name
        if file.is_symlink() or hashlib.sha256(file.read_bytes()).hexdigest() != expected_hash:
            raise ValueError("Reranker file hash mismatch")
    actual_files = {file.name for file in path.iterdir() if file.name != "manifest.json"}
    if actual_files != set(files):
        raise ValueError("Unrecorded reranker files")
    if manifest.get("model_version") != f"cross-encoder-{files['model.safetensors'][:16]}":
        raise ValueError("Reranker version does not identify its weights")
    return manifest


class SeriesReranker:
    def __init__(self, model, manifest):
        self.model = model
        self.manifest = manifest
        self.version = manifest["model_version"]
        self.document_policy = COMPATIBILITY_POLICY if manifest.get("document_version") == LEGACY_VERSION else "retrieved-document-1"

    @classmethod
    def load(cls, path: Path, embedding_revision: str):
        manifest = validate_artifact(path, embedding_revision)
        from sentence_transformers import CrossEncoder

        model = CrossEncoder(
            str(path), device="cpu", max_length=manifest["max_length"],
            local_files_only=True, trust_remote_code=False,
        )
        return cls(model, manifest)

    def rank(self, query, records):
        selected = records[:self.manifest["max_candidates"]]
        ids = [record["id"] for record in records]
        if len(set(ids)) != len(ids):
            raise ValueError("Duplicate candidate series")
        if len(selected) < 2:
            return {"original_order": ids, "proposed_order": list(ids), "scores": []}
        pairs = [[query, scoring_document(record) if self.manifest.get("document_version") == LEGACY_VERSION else record["document"]] for record in selected]
        if any(not isinstance(document, str) or not document for _, document in pairs):
            raise ValueError("Missing candidate document")
        scores = self.model.predict(pairs, batch_size=5, show_progress_bar=False).reshape(-1).tolist()
        if len(scores) != len(selected) or not all(math.isfinite(score) for score in scores):
            raise ValueError("Invalid reranker scores")
        protected = [i for i, row in enumerate(selected) if row.get("match_type") in PROTECTED]
        semantic = [i for i in range(len(selected)) if i not in protected]
        penalties = dollar_mismatch_penalties(query, selected)
        # Python's stable sort keeps the original order when scores tie.
        order = protected + sorted(semantic, key=lambda i: (penalties[i], -scores[i]))
        return {
            "original_order": ids,
            "proposed_order": [selected[i]["id"] for i in order] + ids[len(selected):],
            "scores": [{"series_id": row["id"], "score": score} for row, score in zip(selected, scores)],
        }


class CandidateReranker:
    def __init__(self, mode="off", scorer=None, error=None):
        if mode not in {"off", "shadow", "active"}:
            raise ValueError("RERANKER_MODE must be off, shadow or active")
        self.mode, self.scorer, self.error = mode, scorer, error
        self._inference_lock = Lock()
        self._stats_lock = Lock()
        self._counts = Counter()

    @classmethod
    def from_env(cls, embedding_revision):
        mode = os.getenv("RERANKER_MODE", "active").strip().lower()
        instance = cls(mode)
        if mode != "off":
            try:
                path = os.getenv("RERANKER_MODEL_PATH", "/app/artifacts/series-reranker-v1")
                if not path:
                    raise ValueError("Missing model path")
                instance.scorer = SeriesReranker.load(Path(path), embedding_revision)
            except Exception as error:
                # No exception text or filesystem paths in public status/logs.
                instance.error = type(error).__name__
                LOGGER.warning("reranker_unavailable", extra={"error_type": instance.error})
        return instance

    def status(self):
        with self._stats_lock:
            return {
                "mode": self.mode, "available": self.scorer is not None,
                "model_version": self.scorer.version if self.scorer else None,
                "policy_version": POLICY_VERSION,
                "error_type": self.error, "counts": dict(self._counts),
                "document_policy": getattr(self.scorer, "document_policy", None),
                "retrieval_document_version": DOCUMENT_VERSION,
                "model_document_version": self.scorer.manifest.get("document_version") if isinstance(getattr(self.scorer, "manifest", None), dict) else None,
            }

    def _count(self, outcome):
        with self._stats_lock:
            self._counts[outcome] += 1

    def observe(self, query, records, *, semantic_only=False):
        started = perf_counter()
        def fallback(outcome):
            self._count(outcome)
            event = {"event":"reranker_outcome", "outcome":outcome, "mode":self.mode,
                "query_sha256":hashlib.sha256(query.encode("utf-8")).hexdigest(),
                "candidate_count":len(records), "latency_ms":round((perf_counter()-started)*1000,3),
                "model_version": self.scorer.version if self.scorer else None,
                "policy_version": POLICY_VERSION,
                "document_policy": getattr(self.scorer, "document_policy", None)}
            LOGGER.info(event["event"],extra=event)
            return event
        if self.mode == "off":
            fallback("off")
            return
        if self.scorer is None:
            return fallback("unavailable")
        if semantic_only or len(records) < 2:
            return fallback("skipped")
        # Active requests wait at most two seconds; shadow work never queues.
        if not self._inference_lock.acquire(timeout=2 if self.mode == "active" else 0):
            return fallback("busy")
        started = perf_counter()
        event = {
            "event": f"reranker_{self.mode}", "model_version": self.scorer.version,
            "document_policy": getattr(self.scorer, "document_policy", None),
            "retrieval_document_version": DOCUMENT_VERSION,
            "candidate_count": len(records),
            "policy_version": POLICY_VERSION,
            "query_sha256": hashlib.sha256(query.encode("utf-8")).hexdigest(),
        }
        try:
            event.update(self.scorer.rank(query, records))
            event["outcome"] = "compared"
            event["applied_order"] = event["proposed_order"] if self.mode == "active" else event["original_order"]
        except Exception as error:
            event.update(outcome="failed", error_type=type(error).__name__)
        finally:
            self._inference_lock.release()
        event["latency_ms"] = round((perf_counter() - started) * 1000, 3)
        self._count(event["outcome"])
        LOGGER.info(event["event"], extra=event)
        return event

    def apply(self, query, records, *, semantic_only=False):
        """Return reordered copies with provenance; never change the input records."""
        event = self.observe(query, records, semantic_only=semantic_only)
        if self.mode != "active" or semantic_only:
            return records
        applied = event["outcome"] == "compared"
        positions = {row["id"]: i + 1 for i, row in enumerate(records)}
        scores = {row["series_id"]: row["score"] for row in event.get("scores", [])}
        by_id = {row["id"]: row for row in records}
        ordered = (
            [by_id[series_id] for series_id in event["proposed_order"]]
            if applied else records
        )
        result = []
        for rank, row in enumerate(ordered, 1):
            status = event["outcome"]
            if applied:
                status = "applied" if row["id"] in scores else "skipped"
            result.append({**row, "reranking": {
                "status": status,
                "model_version": self.scorer.version if self.scorer else None,
                "policy_version": POLICY_VERSION,
                "score": scores.get(row["id"]),
                "original_rank": positions[row["id"]] if applied else rank, "rank": rank,
            }})
        return result

"""Export actual production RAG retrieval without labels or candidate injection.

Default path: raw text -> /search (semantic_only=False) -> active trained
reranker, with exact-ID/reviewed-alias protection retained and identified.
Only the first five candidates are scored by the deployed reranker even when
top_k is 10 or 20. Exact-ID searches can legitimately return just one candidate.

This module's default path uses the standard library and can run beside the Jev
SDK. The optional API-augmentation path imports the existing production parser
and contracts and MUST run separately in the locked services/api environment.
It is a baseline-as-deployed comparator, never implicit Jev candidate padding.
No FRED observations, Jev calls, .env reads, ingestion or model training occur.
"""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import sys
from time import perf_counter
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[3]
DEFAULT_URL = "http://127.0.0.1:8001"
PROTECTED_MATCHES = {"exact_id", "reviewed_alias"}
CATALOG_PATH = ROOT / "configs/fred_catalog.json"
MODEL_PATH = ROOT / "artifacts/series-reranker-v1"
METADATA_FIELDS = ("title", "units", "frequency", "seasonal_adjustment")


def _sha(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


@lru_cache(maxsize=1)
def load_catalog() -> dict[str, dict]:
    """All 1,000 real catalog records, including notes and temporal availability.

    Returned data is read-only by convention; callers should copy before editing.
    It is descriptive metadata, not numerical history or ground-truth labels.
    """
    snapshot = json.loads(CATALOG_PATH.read_bytes())
    rows = snapshot["series"]
    result = {row["id"]: dict(row) for row in rows}
    if len(result) != len(rows) or len(result) != 1000:
        raise ValueError("Expected the pinned 1,000-series unique metadata catalog")
    return result


@lru_cache(maxsize=1)
def local_provenance() -> dict:
    manifest = json.loads((MODEL_PATH / "manifest.json").read_bytes())
    weights_sha = _sha(MODEL_PATH / "model.safetensors")
    if weights_sha != manifest["files"]["model.safetensors"]:
        raise ValueError("Selected local reranker weights differ from their manifest")
    if manifest["catalog_fingerprint"] != _sha(CATALOG_PATH):
        raise ValueError("Reranker and local catalog fingerprints differ")
    paths = (
        "services/rag_api/api.py", "services/rag_api/chroma_store.py",
        "services/rag_api/reranker.py", "services/rag_api/ranking_policy.py",
        "services/rag_api/catalog.py", "services/rag_api/chunking.py",
        "services/rag_api/cleaning.py", "services/rag_api/uv.lock",
        "services/api/src/antagonist_api/retrieval.py",
        "configs/catalog.yaml", "configs/chunking_policy.yaml",
    )
    return {
        "catalog_fingerprint": manifest["catalog_fingerprint"],
        "catalog_series": len(load_catalog()),
        "embedding_revision": manifest["embedding_revision"],
        "document_version": manifest["document_version"],
        "reranker_model_version": manifest["model_version"],
        "reranker_weights_sha256": weights_sha,
        "reranker_manifest_sha256": _sha(MODEL_PATH / "manifest.json"),
        "reranker_max_candidates": manifest["max_candidates"],
        "local_source_sha256": {path: _sha(ROOT / path) for path in paths},
        "source_hash_limit": "Local checkout hashes; running service identity is checked through /ready and per-result fingerprints.",
    }


def _url(base_url):
    parts = urlsplit(base_url)
    if (parts.scheme != "http" or parts.hostname not in {"localhost", "127.0.0.1", "::1"}
            or parts.username or parts.password or parts.query or parts.fragment or parts.path not in {"", "/"}):
        raise ValueError("This exporter only accesses an unauthenticated local RAG HTTP origin")
    return base_url.rstrip("/")


def _json_request(base_url, path, body=None):
    encoded = json.dumps(body).encode("utf-8") if body is not None else None
    request = Request(_url(base_url) + path, data=encoded,
                      headers={"Content-Type": "application/json"} if encoded is not None else {})
    with urlopen(request, timeout=90) as response:
        return json.load(response)


def service_ready(base_url=DEFAULT_URL) -> dict:
    ready = _json_request(base_url, "/ready")
    provenance = local_provenance()
    if not isinstance(ready, dict) or ready.get("ready") is not True or ready.get("count") != len(load_catalog()):
        raise ValueError("RAG is not ready with the complete catalog")
    for field in ("catalog_fingerprint", "embedding_revision", "document_version"):
        if ready.get(field) != provenance[field]:
            raise ValueError(f"Running RAG {field} differs from the selected local artifact")
    model = ready.get("reranker", {})
    if (model.get("mode") != "active" or model.get("available") is not True
            or model.get("model_version") != provenance["reranker_model_version"]):
        raise ValueError("The selected trained reranker must be available in active mode")
    return ready


def _validate_input(text, top_k):
    if not isinstance(text, str) or not text.strip() or len(text) > 8000:
        raise ValueError("A nonempty raw query of at most 8,000 characters is required")
    if isinstance(top_k, bool) or not isinstance(top_k, int) or not 1 <= top_k <= 20:
        raise ValueError("top_k must be an integer between 1 and 20")


def retrieve(text: str, top_k: int = 5, base_url: str = DEFAULT_URL) -> dict:
    """Raw production RAG top-k, without API parser-based candidate additions."""
    _validate_input(text, top_k)
    ready = service_ready(base_url)
    body = {"query": text, "top_k": top_k, "semantic_only": False}
    started = perf_counter()
    records = _json_request(base_url, "/search", body)
    elapsed_ms = (perf_counter() - started) * 1000
    if not isinstance(records, list) or len(records) > top_k:
        raise ValueError("Unexpected RAG result shape or candidate count")
    candidates, provenance, details, seen = [], [], [], set()
    catalog = load_catalog()
    for rank, row in enumerate(records, 1):
        sid = row["id"]
        if sid not in catalog or sid in seen:
            raise ValueError("Unknown or duplicate returned catalog series")
        seen.add(sid)
        meta, expected = row["metadata"], catalog[sid]
        if any(meta.get(field) != expected[field] for field in METADATA_FIELDS):
            raise ValueError("Returned metadata differs from the pinned catalog")
        if any(row.get(field) != ready[field] for field in ("catalog_fingerprint", "embedding_revision", "document_version")):
            raise ValueError("Returned index fingerprints differ from service readiness")
        prefix, separator, chunk_number = row["chunk_id"].rpartition("#")
        if prefix != sid or separator != "#" or not chunk_number.isascii() or not chunk_number.isdecimal():
            raise ValueError("Returned chunk does not identify its actual series")
        distance = row["distance"]
        if isinstance(distance, bool) or not isinstance(distance, (float, int)) or not math.isfinite(distance):
            raise ValueError("Invalid retrieval distance")
        match = row.get("match_type")
        if match not in {"semantic", "exact_id", "reviewed_alias"}:
            raise ValueError("Unknown production retrieval match type")
        reranking = row.get("reranking")
        if not isinstance(reranking, dict) or reranking.get("model_version") != ready["reranker"]["model_version"]:
            raise ValueError("Missing or incompatible trained-reranker provenance")
        if reranking.get("rank") != rank:
            raise ValueError("Returned reranker rank disagrees with result order")
        score_type = {"exact_id": "exact series ID match", "reviewed_alias": "reviewed metric alias match"}.get(
            match, "cosine distance (lower is closer)")
        candidate = {
            "series_id": sid, **{field: meta[field] for field in METADATA_FIELDS},
            "provider": "FRED", "source_url": f"https://fred.stlouisfed.org/series/{sid}",
            "chunk_id": row["chunk_id"], "score": distance, "score_type": score_type,
            "embedding_revision": row["embedding_revision"], "reranking": reranking,
        }
        candidates.append(candidate)
        provenance.append({
            "series_id": sid, "rank": rank, "match_type": match,
            "protected_rule_match": match in PROTECTED_MATCHES,
            "candidate_source": "indexed exact-ID lookup" if match == "exact_id" else
                                "indexed reviewed-alias lookup" if match == "reviewed_alias" else "semantic index retrieval",
            "reranking": reranking,
        })
        details.append({**candidate, "catalog_metadata": dict(expected), "retrieved_document": row["document"]})
    return {
        "query": text, "top_k": top_k, "request": body, "elapsed_ms": elapsed_ms,
        "service_ready": ready, "raw_results": records, "candidate_context": candidates,
        "candidate_provenance": provenance, "detailed_candidates": details,
        "api_parser_augmentation_applied": False,
        "reranker_limit": "The deployed model scores at most the first five initial candidates; later candidates retain original order and skipped status.",
    }


def retrieve_api_augmented(text: str, top_k: int = 5, base_url: str = DEFAULT_URL) -> dict:
    """Run the actual API retriever, separately, in its locked API environment.

    Every supplemental candidate is fetched from the real index by an ID named
    by the existing compositional parser. No expected labels are accepted here.
    """
    _validate_input(text, top_k)
    ready = service_ready(base_url)
    for relative in ("services/api/src", "ml/src", "packages/contracts/src"):
        source = str(ROOT / relative)
        if source not in sys.path:
            sys.path.insert(0, source)
    from antagonist_api.retrieval import SeriesRetriever

    class TracedRetriever(SeriesRetriever):
        def __init__(self):
            super().__init__(base_url=base_url)
            self.calls = []

        def _search(self, query, count):
            result = super()._search(query, count)
            self.calls.append({"query": query, "top_k": count,
                               "candidate_context": [row.model_dump(mode="json") for row in result]})
            return result

    retriever = TracedRetriever()
    started = perf_counter()
    candidates = retriever.retrieve(text, top_k=top_k)
    result = [row.model_dump(mode="json") for row in candidates]
    initial_ids = {row["series_id"] for row in retriever.calls[0]["candidate_context"]}
    return {
        "query": text, "top_k": top_k, "elapsed_ms": (perf_counter() - started) * 1000,
        "service_ready": ready, "candidate_context": result, "search_calls": retriever.calls,
        "api_parser_augmentation_applied": True,
        "parser_requested_exact_queries": [call["query"] for call in retriever.calls[1:]],
        "added_series_ids": [row["series_id"] for row in result if row["series_id"] not in initial_ids],
        "scope": "Actual API SeriesRetriever including existing-parser exact-ID supplementation; keep separate from raw RAG inputs to Jev.",
    }


def augment_explicit_ids(text: str, original: dict, base_url: str = DEFAULT_URL) -> dict:
    """Append real lookups for source IDs to an unchanged prior candidate pool.

    This is a separate experimental retrieval arm. It preserves the original
    ordering and candidates, records every explicit source span and exact query,
    and never uses expected labels or the parser's predictions to select an ID.
    """
    from explicit_ids import VERSION, explicit_series_mentions

    _validate_input(text, original.get("top_k", 5))
    if original.get("query") != text:
        raise ValueError("Frozen retrieval query differs from source text")
    result = deepcopy(original)
    if original.get("status") not in {None, "ok"}:
        result["explicit_id_augmentation_applied"] = False
        return result
    mentions = explicit_series_mentions(text, load_catalog())
    requested = list(dict.fromkeys(row["series_id"] for row in mentions))
    found = {row["series_id"] for row in result["candidate_context"]}
    calls, added = [], []
    started = perf_counter()
    for sid in requested:
        if sid in found:
            continue
        exact = retrieve(sid, top_k=1, base_url=base_url)
        if (len(exact["candidate_context"]) != 1
                or exact["candidate_context"][0]["series_id"] != sid
                or exact["candidate_provenance"][0]["match_type"] != "exact_id"):
            raise ValueError("Explicit source ID lookup did not return its indexed exact match")
        result["candidate_context"].extend(exact["candidate_context"])
        found.add(sid)
        added.append(sid)
        calls.append(exact)
    result["explicit_id_augmentation_applied"] = True
    result["explicit_id_augmentation"] = {
        "version": VERSION, "source_mentions": mentions,
        "source_series_ids": requested, "search_calls": calls,
        "added_series_ids": added, "elapsed_ms": (perf_counter() - started) * 1000,
        "candidate_pool_policy": "Preserve prior candidates/order, then append missing source-explicit IDs obtained from actual RAG exact lookups.",
    }
    result["base_retrieval_scope"] = result.get("scope")
    result["scope"] = "Frozen prior retrieval plus experimental source-explicit identifier lookups; not the unchanged deployed API retrieval arm."
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--query")
    source.add_argument("--input", type=Path, help="JSON list of text strings or objects with id/text; other fields are never used")
    source.add_argument("--augment-export", type=Path, help="Preserve a frozen export and append actual lookups for source-explicit IDs as a distinct arm")
    parser.add_argument("--top-k", type=int, choices=range(1, 21), default=5)
    parser.add_argument("--base-url", default=DEFAULT_URL)
    parser.add_argument("--api-augmentation", action="store_true", help="Only in uv run --project services/api --locked python")
    parser.add_argument("--progress-every", type=int, default=50, help="Print counts every N inputs; zero disables progress")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.progress_every < 0:
        parser.error("--progress-every cannot be negative")
    if args.output.exists():
        parser.error("Refusing to overwrite an existing retrieval export")
    base_report = None
    if args.augment_export:
        if args.api_augmentation:
            parser.error("--augment-export preserves the supplied arm; do not combine it with --api-augmentation")
        data = args.augment_export.read_bytes()
        base_report = json.loads(data)
        inputs = [{"id": row["id"], "text": row["query"], "base_result": row}
                  for row in base_report["results"]]
        if not inputs or len({row["id"] for row in inputs}) != len(inputs):
            parser.error("Frozen export must contain nonempty, unique case IDs")
        input_sha = hashlib.sha256(data).hexdigest()
    elif args.input:
        data = args.input.read_bytes()
        inputs = json.loads(data)
        if not isinstance(inputs, list) or not inputs:
            parser.error("Input must be a nonempty JSON list")
        input_sha = hashlib.sha256(data).hexdigest()
    else:
        inputs, input_sha = [args.query], None
    method = retrieve_api_augmented if args.api_augmentation else retrieve
    report = {"created_at_utc": datetime.now(timezone.utc).isoformat(), "input_sha256": input_sha,
              "local_provenance": local_provenance(), "mode": "api_as_deployed" if args.api_augmentation else "raw_rag",
              "results": []}
    if base_report is not None:
        from explicit_ids import VERSION, RULE_PATH
        report.update(mode=base_report["mode"] + "_plus_source_explicit_ids",
                      base_export_path=str(args.augment_export), base_export_sha256=input_sha,
                      source_id_policy=VERSION,
                      source_id_helper_sha256=_sha(Path(__file__).with_name("explicit_ids.py")),
                      reviewed_phrase_patterns_sha256=_sha(RULE_PATH))
    failures = 0
    for number, item in enumerate(inputs):
        text = item if isinstance(item, str) else item.get("text") if isinstance(item, dict) else None
        case_id = item.get("id", str(number)) if isinstance(item, dict) else str(number)
        try:
            result = (augment_explicit_ids(text, item["base_result"], base_url=args.base_url)
                      if base_report is not None else method(text, top_k=args.top_k, base_url=args.base_url))
            row = {"id": case_id, "status": "ok", **result}
            failures += row["status"] != "ok"
        except Exception as error:
            failures += 1
            row = {"id": case_id, "query": text, "status": "error", "error_type": type(error).__name__}
        report["results"].append(row)
        if args.progress_every and (number + 1) % args.progress_every == 0:
            print(json.dumps({"completed": number + 1, "queries": len(inputs), "errors": failures,
                              "mode": report["mode"], "top_k": args.top_k}), flush=True)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as destination:
        json.dump(report, destination, ensure_ascii=False, indent=2)
        destination.write("\n")
    print(json.dumps({"output": str(args.output), "queries": len(inputs), "errors": failures, "mode": report["mode"]}))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

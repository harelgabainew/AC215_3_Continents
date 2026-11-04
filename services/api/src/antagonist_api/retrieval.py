"""HTTP adapter for Martin's metadata search service."""

import logging
import os
from time import perf_counter, monotonic
import httpx
from pydantic import ValidationError
from antagonist_contracts import SeriesCandidate
from .catalog import CATALOG
from .errors import DependencyUnavailable
from .logger import REQUEST_ID_HEADER, correlation_id_ctx, elapsed_ms

LOGGER = logging.getLogger(__name__)


class SeriesRetriever:
    def __init__(
        self, base_url: str | None = None, *, deadline=None, cancel_event=None
    ):
        self.deadline, self.cancel_event = deadline, cancel_event
        self.base_url = (
            base_url or os.getenv("RAG_API_URL", "http://127.0.0.1:8001")
        ).rstrip("/")

    def retrieve(self, text: str, top_k: int = 5) -> list[SeriesCandidate]:
        candidates = self._search(text, top_k)
        # Ranking remains semantic. Reviewed metric mentions additionally request real
        # indexed records by ID, so a missing top-five candidate is not invented.
        from antagonist_ml.inference.argument_context import reviewed_mentions
        from antagonist_ml.inference.explicit_ids import (
            explicit_series_ids,
            REVIEWED_PATTERNS,
        )
        import re

        ids = set(explicit_series_ids(text, CATALOG["series"]))
        for m in re.finditer(r"\b[A-Z][A-Z0-9_]+\b", text):
            if m[0] in CATALOG["series"] and not any(
                x.start() <= m.start() and x.end() > m.end()
                for pattern in REVIEWED_PATTERNS
                for x in pattern.finditer(text)
            ):
                ids.add(m[0])
        for mention in reviewed_mentions(text):
            ids.update(mention["reading"]["series"])
        ids = sorted(ids)
        found = {c.series_id for c in candidates}
        for sid in ids:
            if sid not in found:
                exact = self._search(sid, 5)
                candidates.extend(c for c in exact if c.series_id == sid)
                found.update(c.series_id for c in exact if c.series_id == sid)
        return candidates

    def _search(self, text: str, top_k: int) -> list[SeriesCandidate]:
        if self.cancel_event is not None and self.cancel_event.is_set():
            raise DependencyUnavailable("Metadata retrieval was cancelled.")
        remaining = self.deadline - monotonic() if self.deadline is not None else 60
        if remaining <= 0:
            raise DependencyUnavailable(
                "The metadata retrieval time budget was exceeded."
            )
        started = perf_counter()
        request_id = correlation_id_ctx.get()
        try:
            response = httpx.post(
                f"{self.base_url}/search",
                json={"query": text, "top_k": top_k},
                headers={REQUEST_ID_HEADER: request_id} if request_id else None,
                timeout=min(60, remaining),
            )
            response.raise_for_status()
            records = response.json()
            if not isinstance(records, list):
                raise ValueError("Invalid search response")
            candidates = []
            for record in records:
                series_id = record["id"]
                if series_id not in CATALOG["series"]:
                    continue
                meta, approved = record["metadata"], CATALOG["series"][series_id]
                if not isinstance(meta, dict):
                    raise ValueError("Invalid search metadata")
                if record["embedding_revision"] != CATALOG["embedding_revision"]:
                    raise ValueError(
                        "Embedding revision differs from the reviewed catalog"
                    )
                if record["catalog_fingerprint"] != CATALOG["fingerprint"]:
                    raise ValueError("Metadata catalog differs from the running API")
                if record["document_version"] != CATALOG["document_version"]:
                    raise ValueError("Document policy differs from the running API")
                chunk_id = record["chunk_id"]
                if not isinstance(chunk_id, str):
                    raise ValueError("Invalid chunk ID")
                prefix, separator, number = chunk_id.rpartition("#")
                if (
                    prefix != series_id
                    or not separator
                    or not number.isascii()
                    or not number.isdecimal()
                ):
                    raise ValueError("Invalid chunk ID")
                if any(
                    meta.get(k) != approved[k]
                    for k in ("title", "units", "frequency", "seasonal_adjustment")
                ):
                    raise ValueError("Index metadata differs from the reviewed catalog")
                candidates.append(
                    SeriesCandidate(
                        series_id=series_id,
                        title=meta["title"],
                        units=meta["units"],
                        frequency=meta["frequency"],
                        seasonal_adjustment=meta["seasonal_adjustment"],
                        provider=approved["provider"],
                        chunk_id=chunk_id,
                        score=record["distance"],
                        reranking=record.get("reranking"),
                        score_type={
                            "exact_id": "exact series ID match",
                            "reviewed_alias": "reviewed metric alias match",
                        }.get(
                            record.get("match_type"),
                            "cosine distance (lower is closer)",
                        ),
                        embedding_revision=record["embedding_revision"],
                        source_url=approved["source_url"],
                    )
                )
            LOGGER.debug(
                "rag_search_completed",
                extra={
                    "top_k": top_k,
                    "returned": len(records),
                    "accepted": len(candidates),
                    "duration_ms": elapsed_ms(started),
                },
            )
            return candidates
        except (
            httpx.HTTPError,
            ValueError,
            KeyError,
            TypeError,
            ValidationError,
        ) as error:
            LOGGER.error(
                "rag_search_failed",
                extra={
                    "error_type": type(error).__name__,
                    "status_code": error.response.status_code
                    if isinstance(error, httpx.HTTPStatusError)
                    else None,
                    # Only our own compatibility messages; other errors may echo payloads.
                    "reason": str(error) if type(error) is ValueError else None,
                    "duration_ms": elapsed_ms(started),
                },
            )
            raise DependencyUnavailable(
                "The retrieval service is unavailable or its metadata is incompatible. Rebuild the index and retry."
            ) from None

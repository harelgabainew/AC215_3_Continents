# Reranker diagnostics never call paid inference.
"""Reranker diagnostics must stay independent of paid argument inference."""
from scripts import smoke_reranker


def test_reranker_collection_requests_only_metadata_endpoints(monkeypatch):
    seen = []

    def request(base, path, body=None):
        seen.append((base, path, body))
        return {"reranker": {"mode": "active", "available": True}} if path == "/ready" else []

    monkeypatch.setattr(smoke_reranker, "request", request)
    report = smoke_reranker.collect("http://rag")
    assert "analyses" not in report
    assert len(report["searches"]) == len(smoke_reranker.SEARCHES)
    assert [path for _, path, _ in seen] == ["/ready"] + ["/search"] * len(smoke_reranker.SEARCHES)
    assert all(base == "http://rag" for base, _, _ in seen)


def test_shadow_report_refuses_to_overwrite_baseline_before_network(tmp_path):
    import subprocess
    import sys
    from pathlib import Path

    baseline = tmp_path / "baseline.json"
    baseline.write_text('{"preserve":true}')
    result = subprocess.run(
        [sys.executable, str(Path(smoke_reranker.__file__)), "verify",
         "--baseline", str(baseline), "--output", str(baseline)],
        capture_output=True, text=True, timeout=10,
    )
    assert result.returncode == 2
    assert "Preserve prior evidence" in result.stderr
    assert baseline.read_text() == '{"preserve":true}'

"""Synthetic-only packaging tests: never inspect actual experiment outcomes."""

import copy
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

import evidence


def fixture(root):
    run = root / "runs/h1-atomic-test"
    (run / "source").mkdir(parents=True)
    source = b"print('synthetic source')\n"
    request = {"state": {"claim": "synthetic"}, "questions": {}}
    request_hash = evidence.sha256(json.dumps(request, sort_keys=True, ensure_ascii=False, allow_nan=False).encode())
    protocol = {"adapter": "atomic", "adapter_version": "synthetic", "model": "synthetic-model", "sdk": "synthetic-sdk",
                "request_sha256": [request_hash] * 4, "source_lf_sha256": {"runner.py": evidence.sha256(source)}}
    correct = {"series_id": "EXAMPLE"}
    cases = [
        {"id": "1", "group": "original", "expected": correct,
         "result": {"status": "grounded", "prediction": correct, "latency_ms": 10,
                    "response": {"usage": {"input_tokens": 100, "output_tokens": 5}}}},
        {"id": "2", "group": "original", "expected": None,
         "result": {"status": "abstained", "prediction": None, "latency_ms": 20,
                    "response": {"usage": {"input_tokens": 200, "output_tokens": 7}}}},
        {"id": "3", "group": "paraphrase", "expected": None,
         "result": {"status": "error", "prediction": None, "latency_ms": 30}},
        {"id": "4", "group": "paraphrase", "expected": None,
         "result": {"status": "invalid_response", "prediction": None, "latency_ms": 40}},
    ]
    report = {"protocol": protocol, "finished_at_utc": "2026-11-04T00:00:00Z", "cases": cases}
    (run / "source/runner.py").write_bytes(source)
    for name, value in {"protocol.json": protocol, "requests.json": [request] * 4,
                        "results.json": report, "cases.json": cases, "contexts.json": {},
                        "scored.json": {"summary": {"cases": 4, "exact": 2}, "strata": {"synthetic": {"cases": 4}}}}.items():
        (run / name).write_text(json.dumps(value, indent=2), encoding="utf-8")
    (root / "HYPOTHESES.md").write_text("Synthetic fixture\n", encoding="utf-8")
    (root / "final-freeze.json").write_text('{"frozen":true}\n', encoding="utf-8")
    (root / "uv.lock").write_text("version = 1\n", encoding="utf-8")
    (root / "pyproject.toml").write_text('[project]\nname = "fixture"\n', encoding="utf-8")
    return report


class EvidenceTests(unittest.TestCase):
    def test_round_trip_deterministic_and_compact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            files, manifest = evidence.collect(root)
            self.assertEqual(evidence.archive_bytes(files), evidence.archive_bytes(files))
            output = root / "results/evidence.zip"
            outcome = evidence.build(root, output)
            self.assertTrue(outcome["verified"])
            self.assertEqual(evidence.verify(output), outcome)
            self.assertIn("final-freeze.json", files)
            row = next(row for row in manifest["files"] if row["path"].endswith("/results.json"))
            self.assertLess(row["bytes"], row["source_bytes"])
            with self.assertRaisesRegex(ValueError, "already exists"):
                evidence.build(root, output)

    def test_summary_counts_errors_without_crediting_null_gold(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            files, _ = evidence.collect(root)
            summary = evidence.load_json(files["comparison-summary.json"])
            run = summary["runs"][0]
            self.assertEqual(run["provider_requests_attempted"], 4)
            self.assertEqual(run["attempts_without_usage"], 2)
            self.assertEqual((run["input_tokens"], run["output_tokens"]), (300, 12))
            self.assertEqual((run["latency_p50_ms"], run["latency_p95_ms"]), (25, 38.5))
            self.assertAlmostEqual(run["estimated_input_cost_usd"], 300 * 0.042 / 1000000)
            self.assertEqual(run["strict_h1_per_group"]["original"]["exact"], 2)
            self.assertEqual(run["strict_h1_per_group"]["paraphrase"]["exact"], 0)
            self.assertEqual(run["scored_summary"]["exact"], 2)
            self.assertEqual(summary["environment"]["sdk_versions"], ["synthetic-sdk"])

    def test_replay_does_not_count_inherited_usage_or_latency(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = fixture(Path(tmp))
            report["protocol"] = {"adapter": "hybrid", "mode": "replay", "new_provider_calls": 0}
            summary, latencies = evidence.run_summary("h4-replay", report["protocol"], report)
            self.assertEqual(summary["mode"], "offline_replay")
            self.assertEqual(summary["provider_requests_attempted"], 0)
            self.assertEqual(summary["input_tokens"], 0)
            self.assertEqual(latencies, [])

    def test_allowlist_excludes_secrets_duplicates_and_unknown_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            for name in (".env", "secret.json", "runs/unknown.json", "runs/h1-atomic-test/debug.txt"):
                (root / name).write_text("do not include", encoding="utf-8")
            responses = root / "runs/h1-atomic-test/responses"
            responses.mkdir()
            (responses / "00000.json").write_text("{}", encoding="utf-8")
            files, _ = evidence.collect(root)
            self.assertFalse(any("secret" in name or "debug" in name or "responses" in name or ".env" in name for name in files))
            for path in ("../runner.py", "/runner.py", "runs/../runner.py", "runs\\runner.py", "runs//cases-dev.json"):
                self.assertFalse(evidence.allowed_path(path))

    def test_incomplete_run_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            (root / "runs/h1-atomic-test/results.json").unlink()
            with self.assertRaisesRegex(ValueError, "unfinished"):
                evidence.collect(root)

    def test_changed_frozen_source_or_requests_refused(self):
        for member in ("source/runner.py", "requests.json"):
            with self.subTest(member=member), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                fixture(root)
                path = root / "runs/h1-atomic-test" / member
                path.write_bytes(b"[]" if member.endswith("json") else b"changed source")
                with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                    evidence.collect(root)

    def test_archive_tampering_fails_file_hash_verification(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            path = root / "results/evidence.zip"
            evidence.build(root, path)
            with zipfile.ZipFile(path) as archive:
                files = {name: archive.read(name) for name in archive.namelist()}
            files["HYPOTHESES.md"] = b"tampered\n"
            path.write_bytes(evidence.archive_bytes(files))
            with self.assertRaisesRegex(ValueError, "checksum mismatch"):
                evidence.verify(path)

    def test_missing_or_incorrect_archive_sidecar_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture(root)
            path = root / "results/evidence.zip"
            evidence.build(root, path)
            sidecar = path.with_name("evidence-manifest.json")
            sidecar.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "identity differs"):
                evidence.verify(path)
            sidecar.unlink()
            with self.assertRaisesRegex(ValueError, "Missing archive"):
                evidence.verify(path)

    def test_unsafe_archive_entry_refused_before_extraction(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "unsafe.zip"
            path.write_bytes(evidence.archive_bytes({"MANIFEST.json": b"{}", "comparison-summary.json": b"{}", "../escape.py": b"bad"}))
            with self.assertRaisesRegex(ValueError, "unsafe archive member"):
                evidence.verify(path)

    def test_symlink_to_external_file_is_not_read(self):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as outside:
            root = Path(tmp)
            fixture(root)
            target = Path(outside) / "value"
            target.write_text("do not read", encoding="utf-8")
            (root / "challenge.json").symlink_to(target)
            with self.assertRaisesRegex(ValueError, "Symlink"):
                evidence.collect(root)


if __name__ == "__main__":
    unittest.main()

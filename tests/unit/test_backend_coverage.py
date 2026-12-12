# Coverage gate combines lines (no averaging) and rejects missing reports.
"""The coverage gate must not average percentages or accept missing receipts."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.combine_backend_coverage import combine, normalize_path


class CoverageGateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.documents = {}
        for component, path, covered, missing in [
            ("api", "services/api/src/antagonist_api/main.py", [1], list(range(2, 11))),
            ("rag", "services/rag_api/api.py", [1], []),
            ("ere", "services/ere/src/antagonist_ere/main.py", [1], []),
        ]:
            self.documents[component] = ({"files": {path: {"executed_lines": covered, "missing_lines": missing}}},
                {"component": component, "test_exit_code": 0, "candidate_revision": "test", "source_sha256": {path: "a" * 64}})
        self.write()

    def write(self):
        for component, (report, manifest) in self.documents.items():
            directory = self.root / component
            directory.mkdir(exist_ok=True)
            (directory / "coverage.json").write_text(json.dumps(report), encoding="utf-8")
            (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    def test_line_union_not_average_of_percentages(self):
        result = combine(self.root)
        self.assertEqual(result["backend"]["percent"], 25)
        self.assertFalse(result["passed"])

    def test_default_floor_rejects_sixty_and_accepts_exactly_seventy(self):
        for covered, expected in [(6, False), (7, True)]:
            for report, _manifest in self.documents.values():
                for lines in report["files"].values():
                    lines["executed_lines"] = list(range(1, covered + 1))
                    lines["missing_lines"] = list(range(covered + 1, 11))
            self.write()
            result = combine(self.root)
            self.assertEqual(result["required_floor"], 70)
            self.assertEqual(result["passed"], expected)

    def test_shared_coverage_cannot_rescue_backend_floor(self):
        path = "packages/contracts/src/antagonist_contracts/models.py"
        for report, manifest in self.documents.values():
            report["files"][path] = {"executed_lines": list(range(1, 101)), "missing_lines": []}
            manifest["source_sha256"][path] = "b" * 64
        self.write()
        result = combine(self.root)
        self.assertEqual(result["shared"]["executable_lines"], 100)
        self.assertGreater(result["extended_runtime"]["percent"], 50)
        self.assertFalse(result["passed"])

    def test_missing_failed_or_wrong_revision_receipt_fails(self):
        (self.root / "ere/manifest.json").unlink()
        with self.assertRaisesRegex(ValueError, "Missing ere"):
            combine(self.root)
        self.documents["ere"][1]["test_exit_code"] = 1
        self.write()
        with self.assertRaisesRegex(ValueError, "tests did not pass"):
            combine(self.root)
        self.documents["ere"][1]["test_exit_code"] = 0
        self.documents["ere"][1]["candidate_revision"] = "different"
        self.write()
        with self.assertRaisesRegex(ValueError, "different candidate"):
            combine(self.root)

    def test_shared_source_mismatch_fails(self):
        path = "packages/contracts/src/antagonist_contracts/models.py"
        for component in ("api", "ere"):
            report, manifest = self.documents[component]
            report["files"][path] = {"executed_lines": [1], "missing_lines": [2]}
            manifest["source_sha256"][path] = ("a" if component == "api" else "b") * 64
        self.write()
        with self.assertRaisesRegex(ValueError, "different source"):
            combine(self.root)

    def test_normalizes_container_and_windows_separators(self):
        self.assertEqual(normalize_path("/app/services/api/main.py"), "services/api/main.py")
        self.assertEqual(normalize_path("services\\api\\main.py"), "services/api/main.py")
        for value in ("../secret.py", "C:\\private\\x.py", "/other/x.py"):
            with self.assertRaises(ValueError):
                normalize_path(value)


if __name__ == "__main__":
    unittest.main()

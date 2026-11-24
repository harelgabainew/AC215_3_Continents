"""The coverage report must render every component, and never fail when inputs are missing."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from scripts.coverage_report import (
    MARKER,
    Stats,
    badge,
    badge_endpoint,
    color_for,
    load_pulumi,
    main,
    parse_lcov,
    parse_skipped,
    progress_bar,
    render,
)

API_FILE = "services/api/src/antagonist_api/main.py"
API_LOW = "services/api/src/antagonist_api/low.py"
API_EMPTY = "services/api/src/antagonist_api/empty.py"
RAG_FILE = "services/rag_api/api.py"
ERE_FILE = "services/ere/src/antagonist_ere/main.py"


def file_entry(executed, missing, branches=0, covered_branches=0):
    return {"executed_lines": executed, "missing_lines": missing,
            "summary": {"covered_lines": len(executed), "num_statements": len(executed) + len(missing),
                        "num_branches": branches, "covered_branches": covered_branches}}


class BadgeTests(unittest.TestCase):
    def test_label_and_message_encoding(self):
        self.assertEqual(
            badge("Backend total", 71.34),
            "![Backend total coverage](https://img.shields.io/badge/Backend%20total-71.3%25-green)",
        )
        self.assertIn("/badge/my--label__x-", badge("my-label_x", 90))

    def test_color_thresholds(self):
        cases = [(100, "brightgreen"), (80, "brightgreen"), (79.9, "green"), (65, "green"), (64.9, "yellow"),
                 (50, "yellow"), (49.9, "orange"), (35, "orange"), (34.9, "red"), (0, "red")]
        for percent, color in cases:
            self.assertEqual(color_for(percent), color, percent)

    def test_missing_is_lightgrey_na(self):
        self.assertEqual(color_for(None), "lightgrey")
        self.assertEqual(badge("API", None), "![API coverage](https://img.shields.io/badge/API-n%2Fa-lightgrey)")


class ProgressBarTests(unittest.TestCase):
    def test_bar_cells(self):
        self.assertEqual(progress_bar(0), "░" * 10)
        self.assertEqual(progress_bar(100), "█" * 10)
        self.assertEqual(progress_bar(82.4), "████████░░")
        self.assertEqual(progress_bar(85), "█████████░")
        self.assertEqual(progress_bar(None), "n/a")


class LcovTests(unittest.TestCase):
    LCOV = "TN:\nSF:a.js\nLF:10\nLH:8\nBRF:4\nBRH:2\nend_of_record\nSF:b.js\nLF:5\nLH:5\nBRF:0\nBRH:0\nend_of_record\n"

    def test_parse_sums_records(self):
        stats = parse_lcov(self.LCOV)
        self.assertEqual((stats.covered, stats.total, stats.branches_covered, stats.branches_total), (13, 15, 2, 4))
        self.assertAlmostEqual(stats.percent, 86.666, places=2)

    def test_parse_falls_back_to_da_lines(self):
        stats = parse_lcov("SF:a.js\nDA:1,3\nDA:2,0\nend_of_record\n")
        self.assertEqual((stats.covered, stats.total), (1, 2))

    def test_pulumi_aggregation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for slug, text in (("rag", "LF:10\nLH:10\nend_of_record\n"), ("api", "LF:10\nLH:0\nend_of_record\n")):
                directory = root / f"pulumi-coverage-{slug}"
                directory.mkdir()
                (directory / "lcov.info").write_text("SF:x.js\n" + text, encoding="utf-8")
            programs = load_pulumi(root)
            self.assertEqual(list(programs), ["api", "rag"])
            markdown, _ = render(None, None, root)
            self.assertIn("| Pulumi | █████░░░░░ 50.0% | 10/20 |", markdown)
            self.assertIn("&nbsp;&nbsp;↳ rag | ██████████ 100.0% | 10/10 |", markdown)
            self.assertIn("&nbsp;&nbsp;↳ api | ░░░░░░░░░░ 0.0% | 0/10 |", markdown)


class CoverageFixture(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.backend = self.root / "backend"
        reports = {
            "api": {"/app/" + API_FILE: file_entry([1, 2, 3, 4], [5], 10, 8),
                    API_LOW: file_entry([1], [2, 3, 4], 2, 0),
                    API_EMPTY: file_entry([], []),
                    "packages/contracts/src/x.py": file_entry([1], [], 4, 4)},
            "rag": {RAG_FILE: file_entry([1, 2], [3], 6, 3)},
            "ere": {ERE_FILE: file_entry([1], [], 0, 0)},
        }
        for component, files in reports.items():
            (self.backend / component).mkdir(parents=True)
            (self.backend / component / "coverage.json").write_text(json.dumps({"files": files}), encoding="utf-8")
        self.write_summary(True)
        self.frontend = self.root / "lcov.info"
        self.frontend.write_text("SF:a.ts\nLF:20\nLH:18\nBRF:10\nBRH:9\nend_of_record\n", encoding="utf-8")
        self.pulumi = self.root / "pulumi"
        (self.pulumi / "pulumi-coverage-web").mkdir(parents=True)
        (self.pulumi / "pulumi-coverage-web" / "lcov.info").write_text("LF:4\nLH:3\nend_of_record\n", encoding="utf-8")

    def write_summary(self, passed):
        summary = {"candidate_revision": "abc", "required_floor": 50, "passed": passed,
                   "backend": {"covered_lines": 8, "executable_lines": 13, "percent": 61.5},
                   "components": {"api": {"covered_lines": 5, "executable_lines": 9, "percent": 55.6},
                                  "rag": {"covered_lines": 2, "executable_lines": 3, "percent": 66.7},
                                  "ere": {"covered_lines": 1, "executable_lines": 1, "percent": 100.0}}}
        (self.backend / "summary.json").write_text(json.dumps(summary), encoding="utf-8")


class RenderTests(CoverageFixture):
    def test_full_render(self):
        markdown, total = render(self.backend, self.frontend, self.pulumi, "0123456789abcdef")
        lines = markdown.splitlines()
        self.assertEqual(lines[0], MARKER)
        self.assertEqual(lines[1], "### Coverage")
        self.assertIn("![Backend total coverage](https://img.shields.io/badge/Backend%20total-61.5%25-yellow)", markdown)
        for label in ("API", "RAG", "ERE", "Frontend", "Pulumi"):
            self.assertIn(f"![{label} coverage](", markdown)
        self.assertLess(markdown.index("![API coverage]"), markdown.index("![RAG coverage]"))
        self.assertIn("| Backend total | ██████░░░░ 61.5% | 8/13 | 61.1% (11/18) | ✅ ≥ 50% |", markdown)
        self.assertIn("| API | ██████░░░░ 55.6% | 5/9 | 66.7% (8/12) |", markdown)
        self.assertIn("| Frontend | █████████░ 90.0% | 18/20 | 90.0% (9/10) | — |", markdown)
        self.assertIn("<details><summary>Lowest-covered backend files</summary>", markdown)
        self.assertIn("`services/api/src/antagonist_api/low.py` | API | 25.0% | 1/4", markdown)
        self.assertNotIn("empty.py", markdown)
        self.assertNotIn("packages/contracts", markdown)
        self.assertLess(markdown.index("low.py"), markdown.index("services/rag_api/api.py"))
        self.assertIn("Commit `0123456`", markdown)
        self.assertIn("backend-coverage job", lines[-1])
        self.assertEqual(total.covered, 8)
        self.assertEqual(markdown, render(self.backend, self.frontend, self.pulumi, "0123456789abcdef")[0])

    def test_failed_floor(self):
        self.write_summary(False)
        markdown, _ = render(self.backend, None, None)
        self.assertIn("❌ < 50%", markdown)

    def test_missing_components_render_na(self):
        markdown, total = render(None, None, None)
        self.assertIsNone(total)
        self.assertEqual(markdown.count("lightgrey"), 6)
        self.assertIn("| Backend total | n/a | n/a | n/a | report missing |", markdown)
        self.assertIn("| Frontend | n/a | n/a | n/a | report missing |", markdown)
        self.assertIn("No backend file coverage available.", markdown)
        render(self.root / "nope", self.root / "nope.info", self.root / "nope-dir")

    def test_missing_summary_falls_back_to_coverage_json(self):
        (self.backend / "summary.json").unlink()
        markdown, total = render(self.backend, None, None)
        self.assertEqual((total.covered, total.total), (8, 13))
        self.assertIn("| Backend total | ██████░░░░ 61.5% | 8/13 | 61.1% (11/18) | gate summary missing |", markdown)
        self.assertIn("| Frontend | n/a |", markdown)

    def test_missing_one_backend_component(self):
        (self.backend / "rag" / "coverage.json").unlink()
        markdown, _ = render(self.backend, None, None)
        self.assertIn("| RAG | ███████░░░ 66.7% | 2/3 | n/a | — |", markdown)  # gated line total from summary
        (self.backend / "summary.json").unlink()
        markdown, _ = render(self.backend, None, None)
        self.assertIn("| RAG | n/a | n/a | n/a | report missing |", markdown)

    def test_malformed_inputs_do_not_raise(self):
        (self.backend / "ere" / "coverage.json").write_text("not json", encoding="utf-8")
        (self.backend / "summary.json").write_text("[]", encoding="utf-8")
        self.frontend.write_bytes(b"\xff\xfe garbage")
        render(self.backend, self.frontend, self.pulumi)


class SkippedTests(CoverageFixture):
    SKIP = "skipped, no changes"

    def test_skipped_backend_ignores_present_data(self):
        markdown, total = render(self.backend, self.frontend, self.pulumi, skipped=frozenset({"backend"}))
        self.assertIsNone(total)
        for label in ("Backend total", "API", "RAG", "ERE"):
            self.assertIn(f"| {label} | {self.SKIP} | — | — | {self.SKIP} |", markdown)
            self.assertIn(f"![{label} coverage](https://img.shields.io/badge/{label.replace(' ', '%20')}-skipped-lightgrey)",
                          markdown)
        self.assertIn("Backend skipped: nothing relevant changed in this PR.", markdown)
        self.assertNotIn("low.py", markdown)
        self.assertNotIn("61.5%", markdown)
        self.assertIn("| Frontend | █████████░ 90.0% |", markdown)
        self.assertIn("| Pulumi | ████████░░ 75.0% |", markdown)
        self.assertIn("_Skipped as unchanged in this PR: Backend._", markdown)

    def test_skipped_frontend(self):
        markdown, total = render(self.backend, self.frontend, self.pulumi, skipped=frozenset({"frontend"}))
        self.assertEqual(total.covered, 8)
        self.assertIn(f"| Frontend | {self.SKIP} | — | — | {self.SKIP} |", markdown)
        self.assertIn("![Frontend coverage](https://img.shields.io/badge/Frontend-skipped-lightgrey)", markdown)
        self.assertIn("| Backend total | ██████░░░░ 61.5%", markdown)
        self.assertIn("_Skipped as unchanged in this PR: Frontend._", markdown)

    def test_skipped_infrastructure_has_no_program_rows(self):
        markdown, _ = render(self.backend, self.frontend, self.pulumi, skipped=frozenset({"infrastructure"}))
        self.assertIn(f"| Pulumi | {self.SKIP} | — | — | {self.SKIP} |", markdown)
        self.assertIn("![Pulumi coverage](https://img.shields.io/badge/Pulumi-skipped-lightgrey)", markdown)
        self.assertNotIn("↳", markdown)
        self.assertIn("Lowest-covered backend files", markdown)
        self.assertIn("low.py", markdown)
        self.assertIn("_Skipped as unchanged in this PR: Pulumi._", markdown)

    def test_note_lists_areas_in_fixed_order_and_is_absent_when_nothing_skipped(self):
        markdown, _ = render(None, None, None, skipped=frozenset({"infrastructure", "backend"}))
        self.assertIn("_Skipped as unchanged in this PR: Backend, Pulumi._", markdown)
        self.assertLess(markdown.index("![Pulumi coverage]"), markdown.index("_Skipped as unchanged"))
        self.assertLess(markdown.index("_Skipped as unchanged"), markdown.index("| Component |"))
        self.assertNotIn("Skipped as unchanged", render(self.backend, self.frontend, self.pulumi)[0])
        self.assertNotIn("Skipped as unchanged", render(None, None, None, skipped=frozenset())[0])

    def test_unskipped_missing_area_still_reports_missing(self):
        markdown, _ = render(None, None, None, skipped=frozenset({"backend"}))
        self.assertIn("| Frontend | n/a | n/a | n/a | report missing |", markdown)
        self.assertIn("| Pulumi | n/a | n/a | n/a | report missing |", markdown)
        self.assertIn(f"| API | {self.SKIP} |", markdown)

    def test_all_skipped_is_deterministic(self):
        everything = frozenset({"backend", "frontend", "infrastructure"})
        first = render(self.backend, self.frontend, self.pulumi, "abc1234", skipped=everything)[0]
        self.assertEqual(first, render(self.backend, self.frontend, self.pulumi, "abc1234", skipped=everything)[0])
        self.assertEqual(first.count(self.SKIP), 12)
        self.assertIn("_Skipped as unchanged in this PR: Backend, Frontend, Pulumi._", first)


class CliTests(unittest.TestCase):
    def test_badge_endpoint(self):
        self.assertEqual(badge_endpoint(Stats(713, 1000)),
                         {"schemaVersion": 1, "label": "coverage", "message": "71.3%", "color": "green"})
        self.assertEqual(badge_endpoint(None),
                         {"schemaVersion": 1, "label": "coverage", "message": "n/a", "color": "lightgrey"})

    def test_main_writes_files_and_exits_zero_without_inputs(self):
        with tempfile.TemporaryDirectory() as temp:
            output, badge_path = Path(temp) / "report.md", Path(temp) / "badge.json"
            self.assertEqual(main(["--output", str(output), "--badge-json", str(badge_path)]), 0)
            self.assertTrue(output.read_text(encoding="utf-8").startswith(MARKER))
            self.assertEqual(json.loads(badge_path.read_text(encoding="utf-8"))["message"], "n/a")

    def test_parse_skipped(self):
        self.assertEqual(parse_skipped(""), frozenset())
        self.assertEqual(parse_skipped("  "), frozenset())
        self.assertEqual(parse_skipped("backend,infrastructure"), frozenset({"backend", "infrastructure"}))
        self.assertEqual(parse_skipped(" Backend , frontend ,"), frozenset({"backend", "frontend"}))

    def test_main_skipped_option(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "report.md"
            self.assertEqual(main(["--skipped", "backend, infrastructure", "--output", str(output)]), 0)
            self.assertIn("_Skipped as unchanged in this PR: Backend, Pulumi._", output.read_text(encoding="utf-8"))
            self.assertEqual(main(["--skipped", "", "--output", str(output)]), 0)
            self.assertNotIn("Skipped as unchanged", output.read_text(encoding="utf-8"))

    def test_unknown_skipped_area_exits_nonzero(self):
        with contextlib.redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as raised:
            main(["--skipped", "backend,docs"])
        self.assertNotEqual(raised.exception.code, 0)
        self.assertIn("docs", stderr.getvalue())

    def test_badge_endpoint_skipped(self):
        skipped = {"schemaVersion": 1, "label": "coverage", "message": "skipped", "color": "lightgrey"}
        self.assertEqual(badge_endpoint(Stats(713, 1000), skipped=True), skipped)
        with tempfile.TemporaryDirectory() as temp:
            badge_path = Path(temp) / "badge.json"
            self.assertEqual(main(["--skipped", "backend", "--badge-json", str(badge_path), "--output",
                                   str(Path(temp) / "r.md")]), 0)
            self.assertEqual(json.loads(badge_path.read_text(encoding="utf-8")), skipped)
            main(["--skipped", "frontend", "--badge-json", str(badge_path), "--output", str(Path(temp) / "r.md")])
            self.assertEqual(json.loads(badge_path.read_text(encoding="utf-8"))["message"], "n/a")

    def test_badge_skipped(self):
        self.assertEqual(badge("API", 90, skipped=True),
                         "![API coverage](https://img.shields.io/badge/API-skipped-lightgrey)")


if __name__ == "__main__":
    unittest.main()

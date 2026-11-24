"""Render a markdown coverage report for a pull-request comment or step summary.

Inputs are optional; a missing component renders as n/a and never fails the build.
Areas the CI workflow skipped as unchanged (--skipped) render as "skipped" instead.
Floor enforcement lives in the backend-coverage job (scripts/combine_backend_coverage.py).
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

try:
    from scripts.combine_backend_coverage import PREFIXES, normalize_path
except ImportError:
    from combine_backend_coverage import PREFIXES, normalize_path

MARKER = "<!-- antagonist-coverage-report -->"
BAR_CELLS = 10
LOWEST_FILES = 10
PULUMI_PREFIX = "pulumi-coverage-"
BACKEND_LABELS = {"api": "API", "rag": "RAG", "ere": "ERE"}
AREA_LABELS = {"backend": "Backend", "frontend": "Frontend", "infrastructure": "Pulumi"}
SKIPPED_TEXT = "skipped, no changes"


@dataclass
class Stats:
    """Line and optional branch totals for one component."""

    covered: int
    total: int
    branches_covered: int | None = None
    branches_total: int | None = None

    @property
    def percent(self) -> float | None:
        return 100 * self.covered / self.total if self.total else None

    @property
    def branch_percent(self) -> float | None:
        if not self.branches_total:
            return None
        return 100 * (self.branches_covered or 0) / self.branches_total


@dataclass
class Row:
    name: str
    stats: Stats | None
    floor: str
    indent: bool = False
    skipped: bool = False


def color_for(percent: float | None) -> str:
    if percent is None:
        return "lightgrey"
    for threshold, color in ((80, "brightgreen"), (65, "green"), (50, "yellow"), (35, "orange")):
        if percent >= threshold:
            return color
    return "red"


def format_percent(percent: float | None) -> str:
    return "n/a" if percent is None else f"{percent:.1f}%"


def _badge_part(value: str) -> str:
    return quote(value.replace("-", "--").replace("_", "__"), safe="")


def badge(label: str, percent: float | None, skipped: bool = False) -> str:
    message = "skipped" if skipped else format_percent(percent)
    color = "lightgrey" if skipped else color_for(percent)
    url = f"https://img.shields.io/badge/{_badge_part(label)}-{_badge_part(message)}-{color}"
    return f"![{label} coverage]({url})"


def progress_bar(percent: float | None) -> str:
    if percent is None:
        return "n/a"
    filled = min(BAR_CELLS, max(0, int(percent / 100 * BAR_CELLS + 0.5)))
    return "█" * filled + "░" * (BAR_CELLS - filled)


def _load_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _to_int(value: object) -> int:
    return value if isinstance(value, int) and not isinstance(value, bool) else 0


def parse_lcov(text: str) -> Stats:
    """Sum LF/LH and BRF/BRH over every record; fall back to DA lines when LF is absent."""
    lines_found = lines_hit = branches_found = branches_hit = 0
    record = {"LF": None, "LH": None, "DA": 0, "DAH": 0}
    for raw in [*text.splitlines(), "end_of_record"]:
        line = raw.strip()
        key, _, value = line.partition(":")
        if key in ("LF", "LH"):
            record[key] = int(value) if value.isdigit() else 0
        elif key == "BRF":
            branches_found += int(value) if value.isdigit() else 0
        elif key == "BRH":
            branches_hit += int(value) if value.isdigit() else 0
        elif key == "DA":
            parts = value.split(",")
            record["DA"] += 1
            record["DAH"] += int(len(parts) > 1 and parts[1].isdigit() and int(parts[1]) > 0)
        elif line == "end_of_record":
            lines_found += record["LF"] if record["LF"] is not None else record["DA"]
            lines_hit += record["LH"] if record["LH"] is not None else record["DAH"]
            record = {"LF": None, "LH": None, "DA": 0, "DAH": 0}
    return Stats(lines_hit, lines_found, branches_hit, branches_found)


def load_lcov(path: Path | None) -> Stats | None:
    if path is None or not path.is_file():
        return None
    try:
        return parse_lcov(path.read_text(encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return None


def load_pulumi(directory: Path | None) -> dict[str, Stats]:
    programs: dict[str, Stats] = {}
    if directory is None or not directory.is_dir():
        return programs
    for path in sorted(directory.glob("**/lcov.info")):
        stats = load_lcov(path)
        if stats is None:
            continue
        name = path.parent.name
        name = name.removeprefix(PULUMI_PREFIX) or name
        programs[name] = stats
    return programs


def sum_stats(items: list[Stats]) -> Stats | None:
    if not items:
        return None
    branches = [item for item in items if item.branches_total is not None]
    return Stats(
        sum(item.covered for item in items),
        sum(item.total for item in items),
        sum(item.branches_covered or 0 for item in branches) if branches else None,
        sum(item.branches_total or 0 for item in branches) if branches else None,
    )


def _component_files(report: dict | None, prefix: str) -> list[tuple[str, dict]]:
    files = report.get("files") if report else None
    found = []
    if not isinstance(files, dict):
        return found
    for raw_name, data in files.items():
        try:
            name = normalize_path(str(raw_name))
        except ValueError:
            continue
        if name.startswith(prefix) and isinstance(data, dict):
            found.append((name, data))
    return found


def _file_lines(data: dict) -> tuple[int, int]:
    executed, missing = data.get("executed_lines"), data.get("missing_lines")
    if isinstance(executed, list) and isinstance(missing, list):
        return len(executed), len(executed) + len(missing)
    summary = data.get("summary") if isinstance(data.get("summary"), dict) else {}
    return _to_int(summary.get("covered_lines")), _to_int(summary.get("num_statements"))


def load_backend(directory: Path | None) -> dict:
    """Return component stats, the gate summary, and per-file rows for the backend."""
    result: dict = {"components": {}, "total": None, "summary": None, "files": []}
    if directory is None or not directory.is_dir():
        return result
    summary = _load_json(directory / "summary.json")
    result["summary"] = summary
    summary_components = summary.get("components") if summary else None
    if not isinstance(summary_components, dict):
        summary_components = {}
    for component, prefix in PREFIXES.items():
        files = _component_files(_load_json(directory / component / "coverage.json"), prefix)
        line_covered = line_total = branch_covered = branch_total = 0
        for name, data in files:
            covered, total = _file_lines(data)
            line_covered += covered
            line_total += total
            file_summary = data.get("summary") if isinstance(data.get("summary"), dict) else {}
            branch_covered += _to_int(file_summary.get("covered_branches"))
            branch_total += _to_int(file_summary.get("num_branches"))
            if total:
                result["files"].append((name, component, covered, total))
        gate = summary_components.get(component)
        have_report = bool(files)
        if isinstance(gate, dict) and _to_int(gate.get("executable_lines")):
            line_covered, line_total = _to_int(gate.get("covered_lines")), _to_int(gate.get("executable_lines"))
        elif not have_report:
            continue
        result["components"][component] = Stats(
            line_covered, line_total, branch_covered if have_report else None, branch_total if have_report else None
        )
    gate_total = summary.get("backend") if summary else None
    if isinstance(gate_total, dict) and _to_int(gate_total.get("executable_lines")):
        branch_stats = [s for s in result["components"].values() if s.branches_total is not None]
        result["total"] = Stats(
            _to_int(gate_total.get("covered_lines")),
            _to_int(gate_total.get("executable_lines")),
            sum(s.branches_covered or 0 for s in branch_stats) if branch_stats else None,
            sum(s.branches_total or 0 for s in branch_stats) if branch_stats else None,
        )
    else:
        result["total"] = sum_stats(list(result["components"].values()))
    return result


def backend_floor(backend: dict) -> str:
    summary = backend["summary"]
    if backend["total"] is None:
        return "report missing"
    if not summary or "passed" not in summary:
        return "gate summary missing"
    floor = summary.get("required_floor", 50)
    floor_text = f"{floor:g}" if isinstance(floor, (int, float)) else str(floor)
    return f"✅ ≥ {floor_text}%" if summary["passed"] else f"❌ < {floor_text}%"


def build_rows(backend: dict, frontend: Stats | None, programs: dict[str, Stats],
               skipped: frozenset[str] = frozenset()) -> list[Row]:
    skip_backend = "backend" in skipped
    rows = [Row("Backend total", backend["total"], SKIPPED_TEXT if skip_backend else backend_floor(backend),
                skipped=skip_backend)]
    for component, label in BACKEND_LABELS.items():
        stats = backend["components"].get(component)
        floor = SKIPPED_TEXT if skip_backend else "—" if stats else "report missing"
        rows.append(Row(label, stats, floor, skipped=skip_backend))
    skip_frontend = "frontend" in skipped
    rows.append(Row("Frontend", frontend, SKIPPED_TEXT if skip_frontend else "—" if frontend else "report missing",
                    skipped=skip_frontend))
    if "infrastructure" in skipped:
        rows.append(Row("Pulumi", None, SKIPPED_TEXT, skipped=True))
        return rows
    pulumi_total = sum_stats(list(programs.values()))
    rows.append(Row("Pulumi", pulumi_total, "—" if pulumi_total else "report missing"))
    rows.extend(Row(name, stats, "—", indent=True) for name, stats in programs.items())
    return rows


def render_row(row: Row) -> str:
    name = f"&nbsp;&nbsp;↳ {row.name}" if row.indent else row.name
    if row.skipped:
        return f"| {name} | {SKIPPED_TEXT} | — | — | {row.floor} |"
    stats = row.stats
    if stats is None or stats.percent is None:
        return f"| {name} | n/a | n/a | n/a | {row.floor} |"
    percent = stats.percent
    bar = f"{progress_bar(percent)} {format_percent(percent)}"
    branch_percent = stats.branch_percent
    if branch_percent is None:
        branches = "n/a"
    else:
        branches = f"{format_percent(branch_percent)} ({stats.branches_covered}/{stats.branches_total})"
    return f"| {name} | {bar} | {stats.covered}/{stats.total} | {branches} | {row.floor} |"


def render_lowest(files: list[tuple[str, str, int, int]], skipped: bool = False) -> list[str]:
    lowest = sorted(files, key=lambda item: (item[2] / item[3], item[0]))[:LOWEST_FILES]
    lines = ["<details><summary>Lowest-covered backend files</summary>", ""]
    if skipped:
        lines.append("Backend skipped: nothing relevant changed in this PR.")
    elif not lowest:
        lines.append("No backend file coverage available.")
    else:
        lines += ["| File | Component | Lines | Covered/total |", "| --- | --- | --- | --- |"]
        for name, component, covered, total in lowest:
            lines.append(f"| `{name}` | {BACKEND_LABELS[component]} | {100 * covered / total:.1f}% | {covered}/{total} |")
    lines += ["", "</details>"]
    return lines


def render(backend_dir: Path | None, frontend_lcov: Path | None, pulumi_dir: Path | None,
           revision: str | None = None, *, skipped: frozenset[str] = frozenset()) -> tuple[str, Stats | None]:
    """Return the markdown report and the backend total used for the endpoint badge.

    Areas in ``skipped`` render as skipped whether or not their files exist.
    """
    backend = load_backend(None if "backend" in skipped else backend_dir)
    frontend = None if "frontend" in skipped else load_lcov(frontend_lcov)
    programs = {} if "infrastructure" in skipped else load_pulumi(pulumi_dir)
    rows = build_rows(backend, frontend, programs, skipped)
    badges = [badge(row.name, row.stats.percent if row.stats else None, row.skipped)
              for row in rows if not row.indent]
    lines = [MARKER, "### Coverage", "", " ".join(badges), ""]
    if skipped:
        names = ", ".join(label for area, label in AREA_LABELS.items() if area in skipped)
        lines += [f"_Skipped as unchanged in this PR: {names}._", ""]
    lines += ["| Component | Coverage | Lines | Branches | Floor |", "| --- | --- | --- | --- | --- |"]
    lines += [render_row(row) for row in rows]
    lines += ["", *render_lowest(backend["files"], "backend" in skipped), ""]
    commit = f"Commit `{revision[:7]}`. " if revision else ""
    lines.append(f"_{commit}Floor enforcement lives in the backend-coverage job; this report is informational._")
    return "\n".join(lines) + "\n", backend["total"]


def badge_endpoint(total: Stats | None, skipped: bool = False) -> dict:
    if skipped:
        return {"schemaVersion": 1, "label": "coverage", "message": "skipped", "color": "lightgrey"}
    percent = total.percent if total else None
    return {"schemaVersion": 1, "label": "coverage", "message": format_percent(percent), "color": color_for(percent)}


def parse_skipped(value: str) -> frozenset[str]:
    """Parse a comma-separated, whitespace-tolerant list of skipped areas; empty means none."""
    areas = [part.strip().lower() for part in value.split(",") if part.strip()]
    unknown = [area for area in areas if area not in AREA_LABELS]
    if unknown:
        raise argparse.ArgumentTypeError(
            f"unknown area(s) {', '.join(unknown)}; choose from {', '.join(AREA_LABELS)}"
        )
    return frozenset(areas)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", type=Path, help="merged backend-coverage directory")
    parser.add_argument("--frontend", type=Path, help="frontend lcov.info file")
    parser.add_argument("--pulumi", type=Path, help="directory of pulumi-coverage-<slug>/lcov.info")
    parser.add_argument("--revision", help="commit SHA shown in the footer")
    parser.add_argument("--skipped", type=parse_skipped, default=frozenset(),
                        help="comma-separated areas skipped as unchanged: backend, frontend, infrastructure")
    parser.add_argument("--output", type=Path, help="write markdown here instead of stdout")
    parser.add_argument("--badge-json", type=Path, help="write a shields endpoint JSON for the backend total")
    args = parser.parse_args(argv)
    markdown, total = render(args.backend, args.frontend, args.pulumi, args.revision, skipped=args.skipped)
    if args.output:
        args.output.write_text(markdown, encoding="utf-8")
    else:
        sys.stdout.write(markdown)
    if args.badge_json:
        args.badge_json.write_text(json.dumps(badge_endpoint(total, "backend" in args.skipped)) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

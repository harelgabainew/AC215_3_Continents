"""Package completed experiment evidence; never calls providers or reads secrets.

Build only after final scoring: python evidence.py
Verify an existing package: python evidence.py --verify results/evidence.zip
JSON is compacted losslessly; source/lock bytes are preserved. Per-response files
are excluded because each completed results.json already contains raw responses.
"""

import argparse
from collections import Counter
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import stat
import zipfile


HERE = Path(__file__).resolve().parent
VERSION = "experiment-evidence-v1"
INPUT_PRICE_PER_MILLION_USD = 0.042
RUN_FILES = {"protocol.json", "cases.json", "contexts.json", "requests.json", "results.json", "scored.json"}
STATIC_FILES = {"HYPOTHESES.md", "challenge.json", "final-freeze.json", "pyproject.toml", "uv.lock",
                "README.md", "EVALUATION.md", "RETRIEVAL_FINDINGS.md", "RAG_RUNTIME.md"}
MAX_ENTRY_BYTES = 256 * 1024 * 1024
MAX_TOTAL_BYTES = 4 * 1024 * 1024 * 1024
MAX_ENTRIES = 100000


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                       separators=(",", ":")) + "\n").encode("utf-8")


def load_json(data):
    def pairs(items):
        value = {}
        for key, item in items:
            if key in value:
                raise ValueError("Duplicate JSON key")
            value[key] = item
        return value

    def invalid_constant(_):
        raise ValueError("Non-finite JSON constant")

    return json.loads(data, object_pairs_hook=pairs, parse_constant=invalid_constant)


def allowed_path(name):
    """Only deliberately named experiment evidence can enter the archive."""
    path = PurePosixPath(name)
    if not name or "\\" in name or path.is_absolute() or any(p in {".", "..", ""} for p in name.split("/")):
        return False
    parts = path.parts
    python_name = lambda s: bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\.py", s))
    if len(parts) == 1:
        return parts[0] in STATIC_FILES or python_name(parts[0])
    if parts[0] != "runs":
        return False
    if len(parts) == 2:
        return bool(re.fullmatch(r"(?:baseline|retrieval|cases)-[a-zA-Z0-9_-]+\.json", parts[1]))
    if not re.fullmatch(r"h[1-9][0-9]*-[a-z0-9-]+", parts[1]):
        return False
    if len(parts) == 3:
        return parts[2] in RUN_FILES
    return len(parts) == 4 and parts[2] == "source" and python_name(parts[3])


def discover(root):
    """Inspect only direct allowlisted paths; never recursively collect runs/."""
    paths = [p for p in root.iterdir() if p.is_file() and allowed_path(p.name)]
    runs = root / "runs"
    if not runs.is_dir():
        raise ValueError("Missing experiment runs directory")
    if runs.is_symlink():
        raise ValueError("Symlink evidence directories are forbidden")
    for child in runs.iterdir():
        relative = child.relative_to(root).as_posix()
        if child.is_file() and allowed_path(relative):
            paths.append(child)
        elif child.is_dir() and re.fullmatch(r"h[1-9][0-9]*-[a-z0-9-]+", child.name):
            if child.is_symlink():
                raise ValueError("Symlink run directories are forbidden")
            for filename in sorted(RUN_FILES):
                path = child / filename
                if path.is_file():
                    paths.append(path)
            source = child / "source"
            if source.is_dir():
                if source.is_symlink():
                    raise ValueError("Symlink source directories are forbidden")
                paths.extend(p for p in source.iterdir() if p.is_file() and allowed_path(p.relative_to(root).as_posix()))
    if not paths:
        raise ValueError("No evidence files found")
    return sorted(paths, key=lambda p: p.relative_to(root).as_posix())


def percentile(values, fraction):
    """Linear interpolation between adjacent ranks, including singleton runs."""
    if not values:
        return None
    values = sorted(values)
    rank = (len(values) - 1) * fraction
    lower, upper = math.floor(rank), math.ceil(rank)
    return values[lower] + (values[upper] - values[lower]) * (rank - lower)


def strict_h1_groups(cases):
    groups = {}
    for case in cases:
        result, expected = case.get("result", {}), case.get("expected")
        status, prediction = result.get("status"), result.get("prediction")
        positive = expected is not None
        exact = ((positive and status == "grounded" and prediction == expected)
                 or (not positive and status == "abstained" and prediction is None))
        row = groups.setdefault(str(case.get("group", "ungrouped")),
                                Counter(cases=0, exact=0, positive_cases=0, positive_exact=0,
                                        negative_cases=0, negative_exact=0, unsafe_acceptances=0))
        row["cases"] += 1
        row["exact"] += int(exact)
        row["positive_cases" if positive else "negative_cases"] += 1
        row["positive_exact" if positive else "negative_exact"] += int(exact)
        row["unsafe_acceptances"] += int(not positive and status == "grounded")
    return {name: {**dict(row), "exact_rate": row["exact"] / row["cases"]} for name, row in sorted(groups.items())}


def run_summary(name, protocol, report, scored=None):
    cases = report.get("cases")
    if not isinstance(cases, list) or not report.get("finished_at_utc"):
        raise ValueError(f"Run is incomplete: {name}")
    if report.get("protocol") != protocol:
        raise ValueError(f"Run protocol differs from completed report: {name}")
    api_run = "request_sha256" in protocol and protocol.get("new_provider_calls") != 0
    rows = [case["result"] for case in cases]
    statuses = dict(sorted(Counter(str(row.get("status", "missing")) for row in rows).items()))
    latencies, input_tokens, output_tokens, attempts, responses, missing_usage = [], 0, 0, 0, 0, 0
    if api_run:
        for row in rows:
            latency = row.get("latency_ms")
            valid_latency = isinstance(latency, (int, float)) and not isinstance(latency, bool) and math.isfinite(latency) and latency >= 0
            response = row.get("response")
            # Runner records latency on provider attempts, including failures.
            # Upstream retrieval errors and not-attempted rows have no latency.
            attempted = valid_latency or isinstance(response, dict)
            attempts += int(attempted)
            if valid_latency:
                latencies.append(latency)
            if isinstance(response, dict):
                responses += 1
                usage = response.get("usage", {})
                counts = [usage.get("input_tokens"), usage.get("output_tokens")] if isinstance(usage, dict) else []
                if len(counts) == 2 and all(isinstance(n, int) and not isinstance(n, bool) and n >= 0 for n in counts):
                    input_tokens += counts[0]
                    output_tokens += counts[1]
                else:
                    missing_usage += 1
            elif attempted:
                missing_usage += 1
    summary = {
        "run": name, "mode": "provider_run" if api_run else "offline_replay",
        "adapter": protocol.get("adapter"), "adapter_version": protocol.get("adapter_version"),
        "model": protocol.get("model"), "sdk": protocol.get("sdk"), "cases": len(cases), "statuses": statuses,
        "provider_requests_planned": len(protocol.get("request_sha256", [])) if api_run else 0,
        "provider_requests_attempted": attempts, "provider_responses": responses,
        "latency_observations": len(latencies), "latency_p50_ms": percentile(latencies, 0.50),
        "latency_p95_ms": percentile(latencies, 0.95), "input_tokens": input_tokens,
        "output_tokens": output_tokens, "attempts_without_usage": missing_usage,
        "estimated_input_cost_usd": input_tokens * INPUT_PRICE_PER_MILLION_USD / 1000000,
    }
    if protocol.get("adapter") == "atomic":
        summary["strict_h1_per_group"] = strict_h1_groups(cases)
    if scored is not None:
        summary["scored_summary"] = scored.get("summary")
        summary["scored_strata"] = scored.get("strata")
        summary["canonical_version"] = scored.get("canonical_version")
    return summary, latencies


def build_summary(files):
    runs, all_latencies, baselines, coverage = [], [], {}, []
    for name in sorted(files):
        if re.fullmatch(r"runs/h[1-9][0-9]*-[a-z0-9-]+/protocol\.json", name):
            prefix = name.rsplit("/", 1)[0]
            if prefix + "/results.json" not in files:
                raise ValueError(f"Refusing to package unfinished run: {prefix}")
            protocol = load_json(files[name])
            for filename, digest in protocol.get("source_lf_sha256", {}).items():
                source = files.get(prefix + "/source/" + filename)
                if source is None or sha256(source.replace(b"\r\n", b"\n")) != digest:
                    raise ValueError(f"Frozen source checksum mismatch: {prefix}/{filename}")
            if "request_sha256" in protocol:
                request_file = prefix + "/requests.json"
                if request_file not in files:
                    raise ValueError(f"Missing frozen requests: {prefix}")
                requests = load_json(files[request_file])
                digests = [sha256(json.dumps(request, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()) for request in requests]
                if digests != protocol["request_sha256"]:
                    raise ValueError(f"Frozen request checksum mismatch: {prefix}")
            report = load_json(files[prefix + "/results.json"])
            scored = load_json(files[prefix + "/scored.json"]) if prefix + "/scored.json" in files else None
            summary, latencies = run_summary(prefix.split("/")[1], protocol, report, scored)
            runs.append(summary)
            all_latencies.extend(latencies)
        elif re.fullmatch(r"runs/baseline-[a-zA-Z0-9_-]+\.json", name):
            value = load_json(files[name])
            baselines[name] = {key: value.get(key) for key in ("parser_version", "canonical_version", "retrieval_mode", "summary")}
        elif name.startswith("runs/retrieval-") and "coverage" in name:
            coverage.append(name)
    keys = ("provider_requests_planned", "provider_requests_attempted", "provider_responses",
            "input_tokens", "output_tokens", "attempts_without_usage", "estimated_input_cost_usd")
    totals = {key: sum(run[key] for run in runs) for key in keys}
    provider_statuses = Counter()
    for run in runs:
        if run["mode"] == "provider_run":
            provider_statuses.update(run["statuses"])
    totals.update(provider_runs=sum(run["mode"] == "provider_run" for run in runs),
                  offline_replays=sum(run["mode"] == "offline_replay" for run in runs),
                  statuses=dict(sorted(provider_statuses.items())), latency_observations=len(all_latencies),
                  latency_p50_ms=percentile(all_latencies, 0.5), latency_p95_ms=percentile(all_latencies, 0.95))
    return {"version": VERSION, "runs": runs, "totals": totals, "baseline_exports": baselines,
            "environment": {"models": sorted({run["model"] for run in runs if run["model"]}),
                            "sdk_versions": sorted({run["sdk"] for run in runs if run["sdk"]}),
                            "dependency_files": [name for name in ("pyproject.toml", "uv.lock") if name in files],
                            "final_freeze": "final-freeze.json" if "final-freeze.json" in files else None},
            "coverage_exports": coverage,
            "policy": {"latency_percentile": "linear interpolation between adjacent ranks, pooled actual attempts",
                       "cost": "Known input tokens only, USD 0.042 per million; output tokens reported separately and unpriced. Not an invoice.",
                       "missing_usage": "Failed requests without usage are counted as attempts; their unknown token cost is not estimated.",
                       "replay": "Offline replay never adds inherited response tokens, latency or provider calls to totals.",
                       "h1_exact": "Original six-slot prediction equals original expected; only grounded or explicit abstained outcomes can be correct. Errors never match null gold.",
                       "cohorts": "Each run and group remains separate; no pooled accuracy or independence claim."}}


def collect(root):
    files, entries, total = {}, [], 0
    for path in discover(root):
        name = path.relative_to(root).as_posix()
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError("Symlink or external evidence file")
        size = path.stat().st_size
        if size > MAX_ENTRY_BYTES:
            raise ValueError(f"Evidence file exceeds safety size limit: {name}")
        raw = path.read_bytes()
        data = json_bytes(load_json(raw)) if path.suffix == ".json" else raw
        total += len(data)
        if total > MAX_TOTAL_BYTES:
            raise ValueError("Evidence exceeds total safety size limit")
        files[name] = data
        entries.append({"path": name, "sha256": sha256(data), "bytes": len(data),
                        "source_sha256": sha256(raw), "source_bytes": len(raw),
                        "encoding_policy": "compact_sorted_json" if path.suffix == ".json" else "original_bytes"})
    summary = json_bytes(build_summary(files))
    files["comparison-summary.json"] = summary
    entries.append({"path": "comparison-summary.json", "sha256": sha256(summary), "bytes": len(summary),
                    "source_sha256": None, "source_bytes": None, "encoding_policy": "generated_summary"})
    entries.sort(key=lambda row: row["path"])
    manifest = {"version": VERSION, "files": entries,
                "source_bytes": sum(row["source_bytes"] or 0 for row in entries),
                "packaged_bytes_excluding_manifest": sum(row["bytes"] for row in entries),
                "excluded": ["per-response JSON duplicated inside results.json", "credentials/environment files", "unlisted files and directories"],
                "archive_identity": "The sibling evidence-manifest.json records the archive SHA256; an archive cannot contain its own final hash."}
    files["MANIFEST.json"] = json_bytes(manifest)
    return files, manifest


def archive_bytes(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return buffer.getvalue()


def verify(path):
    archive_data = path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:
        infos = archive.infolist()
        names = [info.filename for info in infos]
        if len(names) != len(set(names)) or len(names) > MAX_ENTRIES:
            raise ValueError("Duplicate or excessive archive entries")
        if not {"MANIFEST.json", "comparison-summary.json"} <= set(names):
            raise ValueError("Missing required package metadata")
        if sum(info.file_size for info in infos) > MAX_TOTAL_BYTES:
            raise ValueError("Archive exceeds safety size limit")
        for info in infos:
            if info.filename not in {"MANIFEST.json", "comparison-summary.json"} and not allowed_path(info.filename):
                raise ValueError("Unlisted or unsafe archive member")
            if (info.is_dir() or info.file_size > MAX_ENTRY_BYTES or info.flag_bits & 1
                    or stat.S_ISLNK(info.external_attr >> 16)
                    or info.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}):
                raise ValueError("Unsafe archive metadata")
        manifest = load_json(archive.read("MANIFEST.json"))
        rows = manifest.get("files", [])
        expected = {row["path"]: row for row in rows}
        if len(expected) != len(rows) or set(names) != set(expected) | {"MANIFEST.json"}:
            raise ValueError("Manifest file set differs from archive")
        for name, row in expected.items():
            data = archive.read(name)
            if len(data) != row["bytes"] or sha256(data) != row["sha256"]:
                raise ValueError(f"Manifest checksum mismatch: {name}")
        sidecar_path = path.with_name("evidence-manifest.json")
        if not sidecar_path.is_file():
            raise ValueError("Missing archive SHA256 sidecar evidence-manifest.json")
        sidecar = load_json(sidecar_path.read_bytes())
        if (sidecar.get("archive_sha256") != sha256(archive_data) or sidecar.get("archive_bytes") != len(archive_data)
                or sidecar.get("manifest_sha256") != sha256(archive.read("MANIFEST.json"))):
            raise ValueError("Archive identity differs from sidecar")
    return {"verified": True, "archive_sha256": sha256(archive_data), "archive_bytes": len(archive_data), "files": len(names)}


def build(root, output):
    files, manifest = collect(root)
    data = archive_bytes(files)
    sidecar = {"version": VERSION, "archive": output.name, "archive_sha256": sha256(data),
               "archive_bytes": len(data), "source_bytes": manifest["source_bytes"],
               "uncompressed_archive_bytes": sum(map(len, files.values())), "files": len(files),
               "manifest_sha256": sha256(files["MANIFEST.json"])}
    outputs = {output: data, output.with_name("evidence-manifest.json"): json_bytes(sidecar),
               output.with_name("comparison-summary.json"): files["comparison-summary.json"]}
    if any(path.exists() for path in outputs):
        raise ValueError("An output already exists; use a fresh destination to preserve the previous package")
    output.parent.mkdir(parents=True, exist_ok=True)
    for path, content in outputs.items():
        with path.open("xb") as stream:
            stream.write(content)
    return verify(output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", type=Path, help="Verify an existing archive and its SHA256 sidecar; do not build")
    parser.add_argument("--root", type=Path, default=HERE, help="Experiment root; default is this script's directory")
    parser.add_argument("--output", type=Path, help="Default: <root>/results/evidence.zip; destination must be new")
    args = parser.parse_args()
    if args.verify:
        outcome = verify(args.verify)
    else:
        root = args.root.resolve()
        outcome = build(root, args.output or root / "results/evidence.zip")
    print(json.dumps(outcome, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()

# Every test file is in exactly one lane.
"""Every test file has exactly one home in scripts/test_lanes.py."""

import ast
from pathlib import Path

import pytest

from scripts import test_lanes

ROOT = Path(__file__).resolve().parents[2]


def test_every_test_file_is_in_exactly_one_lane_or_list():
    assert test_lanes.problems(ROOT) == []


@pytest.mark.parametrize("lane", ["api", "rag", "ere", "ml-ere", "ml"])
def test_lanes_are_not_empty(lane):
    assert test_lanes.lane_paths(lane, ROOT)


def test_live_only_files_run_in_no_lane():
    live = {path for entry in test_lanes.LIVE_ONLY for path in test_lanes._expand(entry, ROOT)}
    assert "tests/integration/test_catalog_retrieval.py" in live
    for lane in test_lanes.LANES:
        assert not live & set(test_lanes.lane_paths(lane, ROOT))


def test_not_run_entries_give_a_reason():
    assert all(reason.strip() for reason in test_lanes.NOT_RUN.values())


# Packages that a module-level pytest.importorskip may name, and the lanes whose
# image installs them. A file skipping on a package its lane lacks never runs.
IMAGE_PACKAGES = {
    "antagonist_ere": {"ere"},
    "antagonist_api": {"api", "ere"},  # the ere image copies services/api/src
    "chromadb": {"rag"},
    "sentence_transformers": {"rag"},
}


def _module_importorskips(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        call = node.value if isinstance(node, (ast.Expr, ast.Assign)) else None
        if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                and call.func.attr == "importorskip" and call.args
                and isinstance(call.args[0], ast.Constant)):
            yield call.args[0].value.split(".")[0]


def test_module_level_importorskip_matches_the_lane_image():
    errors = []
    for lane in test_lanes.LANES:
        for name in test_lanes.lane_paths(lane, ROOT):
            path = ROOT / name
            # Test images copy only their own sources; the api image has no
            # services/ere/vertexpipeline, for example. Check what is present.
            if not path.exists():
                continue
            for file in sorted(path.rglob("test_*.py")) if path.is_dir() else [path]:
                for package in _module_importorskips(file):
                    lanes = IMAGE_PACKAGES.get(package)
                    if lanes is None:
                        errors.append(f"{name}: add {package!r} to IMAGE_PACKAGES")
                    elif lane not in lanes:
                        errors.append(f"{name}: skips without {package}, which the {lane} image lacks")
    assert errors == []


def _tree(root, *names):
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")


def test_new_unit_file_defaults_to_api_and_not_rag(tmp_path):
    _tree(tmp_path, "tests/unit/test_brand_new.py", "tests/unit/test_fred.py")
    assert "tests/unit/test_brand_new.py" in test_lanes.lane_paths("api", tmp_path)
    assert "tests/unit/test_fred.py" not in test_lanes.lane_paths("api", tmp_path)
    assert "tests/unit/test_fred.py" in test_lanes.lane_paths("rag", tmp_path)


def test_unassigned_and_missing_files_are_reported(tmp_path):
    _tree(tmp_path, "tests/integration/test_unassigned.py", "golden_dataset/test_other.py")
    errors = test_lanes.problems(tmp_path)
    assert "tests/integration/test_unassigned.py: not in any lane, LIVE_ONLY or NOT_RUN" in errors
    assert "golden_dataset/test_other.py: not in any lane, LIVE_ONLY or NOT_RUN" in errors
    assert "tests/unit/test_fred.py: listed in a lane but missing" in errors
    # Not copied into this tree at all, like the api image: not reported.
    assert not any(error.startswith("services/ere/vertexpipeline") for error in errors)


def test_double_assignment_is_reported(tmp_path, monkeypatch):
    _tree(tmp_path, "tests/ml/test_ere_artifacts.py")
    monkeypatch.setitem(test_lanes.SPECIFIC, "ml-ere", ["tests/ml/test_ere_artifacts.py"])
    errors = test_lanes.problems(tmp_path)
    assert "tests/ml/test_ere_artifacts.py: in more than one lane (ere, ml-ere)" in errors

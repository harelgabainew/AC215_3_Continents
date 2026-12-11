# Images cannot contain tests, credentials or labels.
from scripts.audit_runtime_artifacts import audit, main


def test_finds_nested_evaluation_credentials_and_labels_without_scanning_dependencies(tmp_path):
    paths = ["ml/data/evaluation/grounding_development.json", "golden_dataset/answers.json",
             "services/api/fixtures/private.json", "ml/src/test_labels.py", "nested/google-adc.json"]
    for name in [*paths, ".venv/lib/dependency/tests/test_public.py", "configs/fred_catalog.json"]:
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("private content is never read")
    result = audit(tmp_path)
    assert not result["passed"]
    assert set(result["violations"]) == set(paths)
    assert result["file_count"] == len(paths) + 1


def test_empty_or_wrong_component_image_cannot_pass(tmp_path, capsys):
    assert main(["--root", str(tmp_path), "--component", "api"]) == 1
    path = tmp_path / "services/api/src/antagonist_api/main.py"
    path.parent.mkdir(parents=True)
    path.write_text("# no imported code")
    assert main(["--root", str(tmp_path), "--component", "api"]) == 0
    assert main(["--root", str(tmp_path), "--component", "ere"]) == 1

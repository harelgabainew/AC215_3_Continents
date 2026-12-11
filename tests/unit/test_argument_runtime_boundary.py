# Production code cannot import experiments, tests or golden data.
"""Runtime packages must not depend on retired grounding or experiment code."""
import ast
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

def test_runtime_import_boundary():
    forbidden=('tests','experiments','golden_dataset','antagonist_ml.inference.grounding','antagonist_ml.inference.composition','antagonist_api.orchestration.analysis_pipeline')
    for directory in ['ml/src','services/api/src','packages/contracts/src']:
        for path in (ROOT/directory).rglob('*.py'):
            tree=ast.parse(path.read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                modules=[a.name for a in node.names] if isinstance(node,ast.Import) else [node.module or ''] if isinstance(node,ast.ImportFrom) else []
                assert not any(module==bad or module.startswith(bad+'.') for module in modules for bad in forbidden),path
    for relative in ['ml/src/antagonist_ml/inference/grounding.py','ml/src/antagonist_ml/inference/composition.py','services/api/src/antagonist_api/orchestration/analysis_pipeline.py']:
        assert not (ROOT/relative).exists()

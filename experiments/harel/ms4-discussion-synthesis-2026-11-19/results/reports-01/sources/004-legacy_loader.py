"""Load preserved experimental helpers without leaking generic module aliases."""
import importlib.util
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PREVIOUS = HERE.with_name('ms4-discussion-verification-2026-11-19')


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# The old handoff intentionally derives V3's path from its own bootstrap.HERE.
# Bind that bootstrap only during import and restore every preexisting alias.
_missing = object()
_aliases = {name: sys.modules.get(name, _missing) for name in ('bootstrap', 'handoff')}
try:
    legacy_bootstrap = _load('synthesis_legacy_bootstrap', PREVIOUS / 'bootstrap.py')
    sys.modules['bootstrap'] = legacy_bootstrap
    handoff = _load('synthesis_legacy_handoff', PREVIOUS / 'handoff.py')
    sys.modules['handoff'] = handoff
    runner = _load('synthesis_legacy_runner', PREVIOUS / 'run_experiment.py')
finally:
    for _name, _value in _aliases.items():
        if _value is _missing:
            sys.modules.pop(_name, None)
        else:
            sys.modules[_name] = _value

classifier = handoff.classifier

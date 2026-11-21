"""Experiment imports only; production never imports this folder."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for path in (ROOT, ROOT / 'ml/src', ROOT / 'packages/contracts/src', ROOT / 'services/api/src'):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

"""Use frozen v3 helpers and production contracts without modifying either."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
V3 = HERE.with_name('jev-grounding-v3-2026-11-04')
V2 = HERE.with_name('jev-grounding-v2-2026-11-04')
for p in (V3, ROOT / 'ml/src', ROOT / 'packages/contracts/src', ROOT / 'services/api/src'):
    sys.path.insert(0, str(p))

"""Use the repository's locked API environment; production never imports here."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for source in (ROOT / "ml/src", ROOT / "packages/contracts/src", ROOT / "services/api/src"):
    if str(source) not in sys.path:
        sys.path.insert(0, str(source))

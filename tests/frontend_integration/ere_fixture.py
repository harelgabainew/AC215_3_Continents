"""Test-only artifact served through the production HTTP ERE application.

The tests image contains this module; runtime images cannot import it. Every
report field is synthetic. No FRED, Jev, or scientific computation runs here.
"""

from pathlib import Path
from tempfile import TemporaryDirectory

from antagonist_ere.main import create_app
from tests.ml.test_ere_artifacts import synthetic_bundle


_temporary = TemporaryDirectory(prefix="antagonist-browser-ere-")
_directory, *_ = synthetic_bundle.__wrapped__(Path(_temporary.name))
app = create_app(artifact_dir=_directory)

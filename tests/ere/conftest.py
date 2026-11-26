"""Share the verified synthetic ERE bundle fixture with the service tests."""

# Re-exported so pytest resolves the fixture by name; importing it into the test
# module itself would shadow it with the test parameter (ruff F811).
from tests.ml.test_ere_artifacts import synthetic_bundle  # noqa: F401

# LIVE, opt-in: a real claim from the web proxy to a verdict.
"""Opt-in HTTP end-to-end test through the production web proxy, using real services."""

import os

import pytest

from scripts.smoke_test import run


@pytest.mark.live
@pytest.mark.skipif(
    os.getenv("ANTAGONIST_LIVE_TESTS") != "1",
    reason="Start Docker, then opt in with ANTAGONIST_LIVE_TESTS=1",
)
def test_live_claim_to_verdict():
    run(os.getenv("ANTAGONIST_BASE_URL", "http://127.0.0.1:5175"))

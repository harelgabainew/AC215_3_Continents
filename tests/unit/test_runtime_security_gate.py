# Trivy gate: fixable CVEs block, unfixed ones are reported.
import pytest

from scripts.check_runtime_security import findings


def test_fixable_advisories_block_and_unfixed_findings_remain_reported():
    fixed = dict(VulnerabilityID="test-high", PkgName="library", Severity="HIGH", FixedVersion="2.0")
    unfixed = dict(VulnerabilityID="test-critical", PkgName="library", Severity="CRITICAL")
    rows, blocked = findings({"Metadata": {}, "Results": [{"Vulnerabilities": [fixed, unfixed]}]})
    assert rows == [fixed, unfixed] and blocked == [fixed]
    with pytest.raises(ValueError, match="incomplete"):
        findings({})

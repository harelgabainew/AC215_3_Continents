# Grounding keeps unsupported meaning and never invents a series.
import pytest

from tests.reference.grounding import EXAMPLE, ClaimGrounder


@pytest.mark.parametrize(
    "text,operator",
    [
        (EXAMPLE, "higher"),
        ("The unemployment rate increased from May 2024 to June 2024.", "higher"),
        ("Unemployment fell from May 2024 to June 2024.", "lower"),
        ("The US unemployment rate decreased from May 2024 to June 2024.", "lower"),
        ("UNRATE was unchanged from 2024-05 to 2024-06.", "unchanged"),
        (
            "The United States unemployment rate stayed the same from May 2024 to June 2024.",
            "unchanged",
        ),
        (
            "The U.S. unemployment rate was higher in June 2024 than in May 2024.",
            "higher",
        ),
        ("The US unemployment rate was lower in June 2024 than May 2024.", "lower"),
    ],
)
def test_supported_forms(candidate, text, operator):
    result = ClaimGrounder().ground(text, [candidate])
    assert not result.unresolved_fields
    assert (result.series_id, result.period_a, result.period_b, result.operator) == (
        "UNRATE",
        "2024-05-01",
        "2024-06-01",
        operator,
    )


@pytest.mark.parametrize(
    "text",
    [
        "The U.S. unemployment rate did not increase from May 2024 to June 2024.",
        "The U.S. unemployment rate increased from May 2024 to June 2024 because of the president.",
        "The U.S. unemployment rate increased every month from May 2024 to June 2024.",
        "The California unemployment rate increased from May 2024 to June 2024.",
        "The U.S. youth unemployment rate increased from May 2024 to June 2024.",
        "The U.S. not seasonally adjusted unemployment rate increased from May 2024 to June 2024.",
        "The Vermont unemployment rate increased from May 2024 to June 2024.",
        "The U.S. unemployment rate increased from 2023 to 2024.",
        "GDP increased from May 2024 to June 2024.",
        "UNRATE increased from Smarch 2024 to June 2024.",
        "UNRATE increased from 2024-13 to 2025-01.",
        "The first estimate of UNRATE increased from May 2024 to June 2024.",
    ],
)
def test_never_discards_unsupported_semantics(candidate, text):
    assert ClaimGrounder().ground(text, [candidate]).unresolved_fields


def test_no_invention_when_retrieval_did_not_find_unrate():
    assert ClaimGrounder().ground(EXAMPLE, []).unresolved_fields == ["series_id"]

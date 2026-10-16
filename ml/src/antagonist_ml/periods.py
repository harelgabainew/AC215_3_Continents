"""The observation dates required by an already validated interpretation."""

ANNUAL_MEAN = "Calendar-year mean of 12 monthly observations"


def observation_groups(claim):
    if claim.aggregation == ANNUAL_MEAN:
        return [
            [f"{period[:4]}-{month:02d}-01" for month in range(1, 13)]
            for period in (claim.period_a, claim.period_b)
        ]
    return [[claim.period_a], [claim.period_b]]

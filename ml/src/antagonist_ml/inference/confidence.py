"""Shared Jev admission floor, not a calibrated probability of factual truth.

The default preserves the reviewed 0.65 policy. Jev choices form a normalized
distribution: accepting a maximum of at least 0.65 also separates it from every
runner-up by at least 0.30 (apart from serialization tolerance).
"""
import math
import os

DEFAULT_MIN_PROBABILITY = 0.65
ENV_NAME = "JEV_MIN_PROBABILITY"


def minimum_probability(env=None):
    env = os.environ if env is None else env
    try:
        value = float(env.get(ENV_NAME, DEFAULT_MIN_PROBABILITY))
    except (ValueError, TypeError):
        raise ValueError(f"{ENV_NAME} must be a finite number above 0.5 and at most 1") from None
    if not math.isfinite(value) or not 0.5 < value <= 1:
        raise ValueError(f"{ENV_NAME} must be a finite number above 0.5 and at most 1")
    return value

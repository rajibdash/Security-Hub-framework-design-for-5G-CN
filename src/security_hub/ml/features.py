#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Fixed telemetry feature names and validation.
"""

from collections.abc import Mapping
from math import isfinite

FEATURE_NAMES = (
    "request_rate_per_s",
    "error_rate",
    "latency_ms",
    "auth_failures_per_min",
    "resource_utilization",
    "unique_peers_per_min",
)


def extract_features(metrics: Mapping[str, float]) -> dict[str, float]:
    missing = set(FEATURE_NAMES) - set(metrics)
    if missing:
        raise ValueError(f"missing required metrics: {', '.join(sorted(missing))}")
    values: dict[str, float] = {}
    for name in FEATURE_NAMES:
        value = metrics[name]
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"metric {name!r} must be numeric")
        if not isfinite(value) or value < 0:
            raise ValueError(f"metric {name!r} must be finite and non-negative")
        values[name] = float(value)
    if values["error_rate"] > 1:
        raise ValueError("error_rate must be between 0 and 1")
    if values["resource_utilization"] > 1:
        raise ValueError("resource_utilization must be between 0 and 1")
    return values

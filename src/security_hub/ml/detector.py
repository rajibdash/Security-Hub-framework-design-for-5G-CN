#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Dependency-free robust baseline anomaly detector.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from statistics import median
from typing import Mapping

from security_hub.ml.features import FEATURE_NAMES, extract_features


@dataclass(frozen=True)
class Score:
    anomaly: bool
    score: float
    threshold: float
    model_version: str


class RobustBaselineDetector:
    """Unsupervised robust-z-score baseline with JSON-only model persistence."""

    def __init__(
        self,
        centers: Mapping[str, float],
        scales: Mapping[str, float],
        threshold: float,
        model_version: str,
        training_rows: int,
    ) -> None:
        if set(centers) != set(FEATURE_NAMES) or set(scales) != set(FEATURE_NAMES):
            raise ValueError("model must contain the complete, fixed feature set")
        if (
            isinstance(threshold, bool)
            or not isfinite(threshold)
            or threshold <= 0
            or isinstance(training_rows, bool)
            or training_rows < 2
            or not model_version.strip()
        ):
            raise ValueError("invalid model metadata")
        if any(
            isinstance(value, bool) or not isfinite(value)
            for value in (*centers.values(), *scales.values())
        ):
            raise ValueError("model centers and scales must be finite numbers")
        if any(scale <= 0 for scale in scales.values()):
            raise ValueError("feature scales must be positive")
        self.centers = dict(centers)
        self.scales = dict(scales)
        self.threshold = float(threshold)
        self.model_version = model_version
        self.training_rows = training_rows

    @classmethod
    def fit(
        cls,
        rows: list[Mapping[str, float]],
        threshold: float = 3.5,
        model_version: str = "robust-baseline-v1",
    ) -> RobustBaselineDetector:
        if len(rows) < 2:
            raise ValueError("at least two baseline rows are required")
        features = [extract_features(row) for row in rows]
        centers = {
            name: median(row[name] for row in features) for name in FEATURE_NAMES
        }
        scales: dict[str, float] = {}
        for name in FEATURE_NAMES:
            deviations = [abs(row[name] - centers[name]) for row in features]
            mad = median(deviations)
            if mad > 0:
                scale = 1.4826 * mad
            else:
                values = sorted(row[name] for row in features)
                q1 = _quantile(values, 0.25)
                q3 = _quantile(values, 0.75)
                iqr = q3 - q1
                scale = iqr / 1.349 if iqr > 0 else max(abs(centers[name]) * 1e-6, 1e-6)
            scales[name] = scale
        return cls(centers, scales, threshold, model_version, len(features))

    def score(self, metrics: Mapping[str, float]) -> Score:
        features = extract_features(metrics)
        anomaly_score = max(
            abs(features[name] - self.centers[name]) / self.scales[name]
            for name in FEATURE_NAMES
        )
        return Score(
            anomaly=anomaly_score >= self.threshold,
            score=anomaly_score,
            threshold=self.threshold,
            model_version=self.model_version,
        )

    def save(self, path: str | Path) -> None:
        payload = {
            "format_version": 1,
            "model_version": self.model_version,
            "threshold": self.threshold,
            "training_rows": self.training_rows,
            "features": {
                name: {"center": self.centers[name], "scale": self.scales[name]}
                for name in FEATURE_NAMES
            },
        }
        Path(path).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> RobustBaselineDetector:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        if payload.get("format_version") != 1 or set(payload.get("features", {})) != set(
            FEATURE_NAMES
        ):
            raise ValueError("unsupported or incomplete model artifact")
        features = payload["features"]
        return cls(
            centers={name: float(features[name]["center"]) for name in FEATURE_NAMES},
            scales={name: float(features[name]["scale"]) for name in FEATURE_NAMES},
            threshold=float(payload["threshold"]),
            model_version=str(payload["model_version"]),
            training_rows=int(payload["training_rows"]),
        )


def _quantile(values: list[float], probability: float) -> float:
    position = (len(values) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(values) - 1)
    fraction = position - lower
    return values[lower] + (values[upper] - values[lower]) * fraction

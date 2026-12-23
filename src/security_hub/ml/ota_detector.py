#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Robust anomaly detector for OTA simulation aggregates.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from statistics import median
from typing import Any, Iterable, Mapping, Sequence


OTA_FEATURE_NAMES = (
    "accepted_mutation_rate",
    "conditional_mutation_rate",
    "targeted_mutation_rate",
    "delivery_rate",
    "transport_reject_rate",
    "application_schema_reject_rate",
    "delivery_timeout_rate",
    "unresolved_rate",
)


@dataclass(frozen=True)
class OtaSimulationScore:
    anomaly: bool
    score: float
    threshold: float
    model_version: str


class OtaSimulationDetector:
    """Transparent robust-z model for advisory lab-run risk review."""

    def __init__(
        self,
        centers: Mapping[str, float],
        scales: Mapping[str, float],
        threshold: float,
        model_version: str,
        training_rows: int,
        validation: Mapping[str, Any] | None = None,
    ) -> None:
        if set(centers) != set(OTA_FEATURE_NAMES) or set(scales) != set(
            OTA_FEATURE_NAMES
        ):
            raise ValueError("model must contain the complete OTA feature set")
        if (
            isinstance(threshold, bool)
            or not isfinite(threshold)
            or threshold <= 0
            or isinstance(training_rows, bool)
            or training_rows < 2
            or not model_version.strip()
        ):
            raise ValueError("invalid OTA model metadata")
        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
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
        self.validation = dict(validation or {})

    @classmethod
    def fit(
        cls,
        rows: Sequence[Mapping[str, float]],
        *,
        threshold: float = 3.5,
        model_version: str = "ota-simulation-anomaly-v1",
    ) -> OtaSimulationDetector:
        if len(rows) < 20:
            raise ValueError("at least 20 nominal training rows are required")
        features = [extract_ota_features(row) for row in rows]
        centers = {
            name: median(row[name] for row in features) for name in OTA_FEATURE_NAMES
        }
        scales: dict[str, float] = {}
        for name in OTA_FEATURE_NAMES:
            deviations = [abs(row[name] - centers[name]) for row in features]
            mad = median(deviations)
            if mad > 0:
                scale = 1.4826 * mad
            else:
                values = sorted(row[name] for row in features)
                q1 = _quantile(values, 0.25)
                q3 = _quantile(values, 0.75)
                scale = (q3 - q1) / 1.349
                if scale == 0:
                    scale = max(abs(centers[name]) * 1e-6, 1e-6)
            scales[name] = scale
        return cls(centers, scales, threshold, model_version, len(features))

    @property
    def validation_passed(self) -> bool:
        gates = self.validation.get("gates")
        return isinstance(gates, Mapping) and gates.get("passed") is True

    def score(self, features: Mapping[str, float]) -> OtaSimulationScore:
        return self._score_values(extract_ota_features(features))

    def _score_values(self, values: Mapping[str, float]) -> OtaSimulationScore:
        anomaly_score = max(
            abs(value - self.centers[name]) / self.scales[name]
            for name, value in values.items()
        )
        return OtaSimulationScore(
            anomaly_score >= self.threshold,
            anomaly_score,
            self.threshold,
            self.model_version,
        )

    def score_report(self, report: Mapping[str, Any]) -> OtaSimulationScore:
        if not isinstance(report, Mapping):
            raise ValueError("report must be a mapping")
        metrics = report.get("metrics")
        if not isinstance(metrics, Mapping):
            raise ValueError("report is missing metrics")
        if metrics.get("actually_injected_packets", 0) <= 0:
            raise ValueError("OTA model requires at least one injected packet")
        rates = metrics.get("rates")
        if not isinstance(rates, Mapping):
            raise ValueError("report is missing rates")
        if (
            metrics.get("accepted_injected_packets") == 0
            and rates.get("conditional_mutation_rate") is None
        ):
            # Every injected packet was rejected, so this rate has no denominator.
            # Score the remaining features instead of inventing a value for it.
            values = extract_ota_features({**rates, "conditional_mutation_rate": 0.0})
            del values["conditional_mutation_rate"]
            return self._score_values(values)
        return self.score(rates)

    def with_validation(
        self, validation: Mapping[str, Any]
    ) -> OtaSimulationDetector:
        return OtaSimulationDetector(
            self.centers,
            self.scales,
            self.threshold,
            self.model_version,
            self.training_rows,
            validation,
        )

    def save(self, path: str | Path) -> None:
        payload = {
            "format_version": 1,
            "model_type": "robust_z_ota_simulation_baseline",
            "model_version": self.model_version,
            "threshold": self.threshold,
            "training_rows": self.training_rows,
            "features": {
                name: {"center": self.centers[name], "scale": self.scales[name]}
                for name in OTA_FEATURE_NAMES
            },
            "validation": self.validation,
        }
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(
            json.dumps(payload, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: str | Path) -> OtaSimulationDetector:
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        features = payload.get("features")
        if (
            payload.get("format_version") != 1
            or payload.get("model_type") != "robust_z_ota_simulation_baseline"
            or not isinstance(features, dict)
            or set(features) != set(OTA_FEATURE_NAMES)
        ):
            raise ValueError("unsupported or incomplete OTA model artifact")
        return cls(
            centers={name: float(features[name]["center"]) for name in OTA_FEATURE_NAMES},
            scales={name: float(features[name]["scale"]) for name in OTA_FEATURE_NAMES},
            threshold=float(payload["threshold"]),
            model_version=str(payload["model_version"]),
            training_rows=int(payload["training_rows"]),
            validation=payload.get("validation", {}),
        )


def extract_ota_features(metrics: Mapping[str, float]) -> dict[str, float]:
    missing = set(OTA_FEATURE_NAMES) - set(metrics)
    if missing:
        raise ValueError(f"missing required OTA metrics: {', '.join(sorted(missing))}")
    values: dict[str, float] = {}
    for name in OTA_FEATURE_NAMES:
        value = metrics[name]
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value < 0
            or value > 1
        ):
            raise ValueError(f"OTA metric {name!r} must be a finite fraction in 0..1")
        values[name] = float(value)
    return values


def validate_detector(
    model: OtaSimulationDetector,
    rows: Iterable[Mapping[str, float]],
    labels: Sequence[bool],
    *,
    max_false_positive_rate: float = 0.05,
    min_recall: float = 0.95,
) -> dict[str, Any]:
    cases = list(rows)
    if not cases or len(cases) != len(labels):
        raise ValueError("validation rows and labels must be non-empty and aligned")
    predictions = [model.score(row).anomaly for row in cases]
    tp = sum(prediction and label for prediction, label in zip(predictions, labels))
    tn = sum(not prediction and not label for prediction, label in zip(predictions, labels))
    fp = sum(prediction and not label for prediction, label in zip(predictions, labels))
    fn = sum(not prediction and label for prediction, label in zip(predictions, labels))
    positives = tp + fn
    negatives = tn + fp
    recall = tp / positives if positives else 0.0
    false_positive_rate = fp / negatives if negatives else 0.0
    passed = false_positive_rate <= max_false_positive_rate and recall >= min_recall
    return {
        "rows": len(cases),
        "nominal_rows": negatives,
        "review_rows": positives,
        "true_positive": tp,
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "recall": recall,
        "false_positive_rate": false_positive_rate,
        "gates": {
            "max_false_positive_rate": max_false_positive_rate,
            "minimum_recall": min_recall,
            "passed": passed,
        },
    }


def _quantile(values: list[float], probability: float) -> float:
    position = (len(values) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(values) - 1)
    fraction = position - lower
    return values[lower] + (values[upper] - values[lower]) * fraction

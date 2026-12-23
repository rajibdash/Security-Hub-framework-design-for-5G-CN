#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Train and validate the OTA simulation anomaly baseline.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
from pathlib import Path

from security_hub.ml.ota_detector import (
    OtaSimulationDetector,
    validate_detector,
)


DATASET_VERSION = "synthetic-ota-outcomes-v2"
DATASET_SEED = 20261201


def synthetic_nominal_row(rng: random.Random) -> dict[str, float]:
    accepted = rng.uniform(0.0, 0.003)
    delivery = rng.uniform(0.955, 0.999)
    return {
        "accepted_mutation_rate": accepted,
        "conditional_mutation_rate": accepted / delivery,
        "targeted_mutation_rate": accepted * rng.uniform(0.0, 0.75),
        "delivery_rate": delivery,
        "transport_reject_rate": rng.uniform(0.0, 0.04),
        "application_schema_reject_rate": rng.uniform(0.0, 0.005),
        "delivery_timeout_rate": rng.uniform(0.0, 0.005),
        "unresolved_rate": 0.0,
    }


def synthetic_review_row(rng: random.Random) -> dict[str, float]:
    accepted = rng.uniform(0.08, 0.45)
    unresolved = rng.choice([0.0, rng.uniform(0.015, 0.08)])
    return {
        "accepted_mutation_rate": accepted,
        "conditional_mutation_rate": rng.uniform(0.20, 0.85),
        "targeted_mutation_rate": accepted * rng.uniform(0.25, 1.0),
        "delivery_rate": rng.uniform(0.65, 0.995),
        "transport_reject_rate": rng.uniform(0.0, 0.08),
        "application_schema_reject_rate": rng.uniform(0.0, 0.04),
        "delivery_timeout_rate": rng.uniform(0.0, 0.10),
        "unresolved_rate": unresolved,
    }


def generate_dataset(
    *,
    seed: int = DATASET_SEED,
    training_rows: int = 320,
    nominal_validation_rows: int = 120,
    review_validation_rows: int = 120,
) -> tuple[list[dict[str, float]], list[dict[str, float]], list[bool]]:
    if min(training_rows, nominal_validation_rows, review_validation_rows) < 20:
        raise ValueError("each synthetic split requires at least 20 rows")
    rng = random.Random(seed)
    training = [synthetic_nominal_row(rng) for _ in range(training_rows)]
    validation = [
        synthetic_nominal_row(rng) for _ in range(nominal_validation_rows)
    ] + [synthetic_review_row(rng) for _ in range(review_validation_rows)]
    labels = [False] * nominal_validation_rows + [True] * review_validation_rows
    return training, validation, labels


def train_validated_model(
    *,
    output: str | Path,
    seed: int = DATASET_SEED,
    model_version: str = "ota-simulation-anomaly-v1",
) -> OtaSimulationDetector:
    training, validation_rows, labels = generate_dataset(seed=seed)
    dataset_bytes = json.dumps(
        {
            "training": training,
            "validation": validation_rows,
            "labels": labels,
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode()
    model = OtaSimulationDetector.fit(
        training, model_version=model_version, threshold=3.5
    )
    validation = validate_detector(model, validation_rows, labels)
    validation.update(
        {
            "dataset": DATASET_VERSION,
            "dataset_seed": seed,
            "dataset_sha256": hashlib.sha256(dataset_bytes).hexdigest(),
            "threshold_selection": "fixed robust-z design threshold",
        }
    )
    if validation["gates"]["passed"] is not True:
        raise RuntimeError("synthetic OTA validation gates did not pass")
    model = model.with_validation(validation)
    model.save(output)
    return model


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Train and validate the dependency-free OTA simulation anomaly baseline."
        )
    )
    parser.add_argument(
        "output",
        nargs="?",
        default="models/ota-simulation-anomaly-v1.json",
        help="destination JSON model artifact",
    )
    parser.add_argument("--seed", type=int, default=DATASET_SEED)
    parser.add_argument("--model-version", default="ota-simulation-anomaly-v1")
    args = parser.parse_args()
    model = train_validated_model(
        output=args.output,
        seed=args.seed,
        model_version=args.model_version,
    )
    validation = model.validation
    print(
        f"trained and validated {model.model_version}: "
        f"rows={validation['rows']} recall={validation['recall']:.3f} "
        f"fpr={validation['false_positive_rate']:.3f} saved={args.output}"
    )


if __name__ == "__main__":
    main()

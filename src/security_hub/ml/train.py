#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Train the telemetry baseline from JSONL input.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from security_hub.ml.detector import RobustBaselineDetector
from security_hub.ml.features import extract_features


def load_jsonl(path: str | Path) -> list[dict[str, float]]:
    rows: list[dict[str, float]] = []
    with Path(path).open(encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
                metrics = extract_features(record["metrics"])
            except (KeyError, TypeError, json.JSONDecodeError, ValueError) as error:
                raise ValueError(f"{path}:{line_number}: {error}") from error
            rows.append(metrics)
    if len(rows) < 2:
        raise ValueError("training input must contain at least two valid baseline events")
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train a robust anomaly baseline from authorized, benign telemetry JSONL."
    )
    parser.add_argument("input", help="JSONL records with a metrics object")
    parser.add_argument("output", help="destination JSON model artifact")
    parser.add_argument("--threshold", type=float, default=3.5)
    parser.add_argument("--model-version", default="robust-baseline-v1")
    args = parser.parse_args()
    model = RobustBaselineDetector.fit(
        load_jsonl(args.input),
        threshold=args.threshold,
        model_version=args.model_version,
    )
    model.save(args.output)
    print(
        f"trained {model.model_version} from {model.training_rows} rows "
        f"and saved {args.output}"
    )


if __name__ == "__main__":
    main()

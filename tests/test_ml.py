#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Tests for the telemetry baseline detector.
"""

import json
import tempfile
import unittest
from pathlib import Path

from security_hub.ml.detector import RobustBaselineDetector
from security_hub.ml.train import load_jsonl


def row(offset: float) -> dict[str, float]:
    return {
        "request_rate_per_s": 100 + offset,
        "error_rate": 0.01,
        "latency_ms": 30 + offset,
        "auth_failures_per_min": 0,
        "resource_utilization": 0.4,
        "unique_peers_per_min": 8,
    }


class MlTests(unittest.TestCase):
    def test_model_round_trip_and_spike_detection(self) -> None:
        model = RobustBaselineDetector.fit([row(0), row(1), row(2), row(3), row(4)])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "model.json"
            model.save(path)
            loaded = RobustBaselineDetector.load(path)

        self.assertFalse(loaded.score(row(2)).anomaly)
        self.assertTrue(
            loaded.score({**row(2), "auth_failures_per_min": 100}).anomaly
        )
        self.assertEqual(loaded.training_rows, 5)

    def test_loader_reports_invalid_line_number(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.jsonl"
            path.write_text(
                json.dumps({"metrics": {"latency_ms": 20}}) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                ValueError, r"bad.jsonl:1: missing required metrics"
            ):
                load_jsonl(path)

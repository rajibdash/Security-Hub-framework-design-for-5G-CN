#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Tests for the OTA anomaly model and agent.
"""

from pathlib import Path
from unittest import TestCase

from security_hub.agents.ota_simulation import OtaSimulationAnalysisAgent
from security_hub.ml.ota_detector import (
    OtaSimulationDetector,
    validate_detector,
)
from security_hub.ml.ota_train import generate_dataset


class OtaMlTests(TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        root = Path(__file__).resolve().parents[1]
        cls.model = OtaSimulationDetector.load(
            root / "models" / "ota-simulation-anomaly-v1.json"
        )

    def test_committed_model_reproduces_validation_gates(self) -> None:
        _, validation_rows, labels = generate_dataset()
        result = validate_detector(self.model, validation_rows, labels)
        self.assertTrue(result["gates"]["passed"])
        self.assertGreaterEqual(result["recall"], 0.95)
        self.assertLessEqual(result["false_positive_rate"], 0.05)
        self.assertTrue(self.model.validation_passed)
        self.assertEqual(self.model.training_rows, 320)

    def test_agent_is_advisory_and_detects_review_case(self) -> None:
        _, validation_rows, labels = generate_dataset()
        review_index = labels.index(True)
        rates = validation_rows[review_index]
        report = {
            "run_id": "ml-review",
            "scenario_id": "synthetic-validation",
            "state": "COMPLETED",
            "tier": "packet_model",
            "metrics": {
                "actually_injected_packets": 100,
                "rates": rates,
            },
        }
        assessment = OtaSimulationAnalysisAgent(self.model).analyze(report)
        self.assertTrue(assessment.anomaly)
        self.assertTrue(assessment.human_approval_required)
        self.assertFalse(assessment.executable)
        self.assertIn("do not apply any production policy", assessment.recommendation)

    def test_agent_rejects_unvalidated_model_and_control_run(self) -> None:
        with self.assertRaisesRegex(ValueError, "has not passed validation"):
            OtaSimulationAnalysisAgent(
                OtaSimulationDetector(
                    self.model.centers,
                    self.model.scales,
                    self.model.threshold,
                    self.model.model_version,
                    self.model.training_rows,
                )
            )
        report = {
            "run_id": "control",
            "scenario_id": "control",
            "state": "COMPLETED",
            "tier": "packet_model",
            "metrics": {
                "actually_injected_packets": 0,
                "rates": {
                    name: 0.0
                    for name in self.model.centers
                },
            },
        }
        with self.assertRaisesRegex(ValueError, "at least one injected packet"):
            OtaSimulationAnalysisAgent(self.model).analyze(report)

#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Advisory analysis of OTA packet-model simulation reports.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Mapping

from security_hub.ml.ota_detector import OtaSimulationDetector


@dataclass(frozen=True)
class OtaSimulationAssessment:
    run_id: str
    scenario_id: str
    anomaly: bool
    score: float
    threshold: float
    model_version: str
    recommendation: str
    human_approval_required: bool = True
    executable: bool = False


class OtaSimulationAnalysisAgent:
    """Advisory analysis of completed lab reports; it cannot enforce policy."""

    def __init__(self, detector: OtaSimulationDetector) -> None:
        if not detector.validation_passed:
            raise ValueError("OTA model artifact has not passed validation gates")
        self._detector = detector

    def analyze(self, report: Mapping[str, Any]) -> OtaSimulationAssessment:
        if report.get("tier") != "packet_model":
            raise ValueError("the committed model is validated only for packet_model runs")
        if report.get("state") != "COMPLETED":
            raise ValueError("only completed simulation reports may be analyzed")
        result = self._detector.score_report(report)
        if result.anomaly:
            recommendation = (
                "Lab run exceeds the validated synthetic baseline; require operator "
                "review and do not apply any production policy or network action."
            )
        else:
            recommendation = (
                "No model threshold exceedance; retain the report for operator review "
                "and do not treat this as a production security decision."
            )
        return OtaSimulationAssessment(
            run_id=str(report["run_id"]),
            scenario_id=str(report["scenario_id"]),
            anomaly=result.anomaly,
            score=result.score,
            threshold=result.threshold,
            model_version=result.model_version,
            recommendation=recommendation,
        )

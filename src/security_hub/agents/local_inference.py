#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: NF-local anomaly inference agent.
"""

from security_hub.ml.detector import RobustBaselineDetector
from security_hub.models import AnomalyAssessment, NetworkEvent


class LocalInferenceAgent:
    """Run bounded anomaly inference near an NF; return evidence, never an action."""

    def __init__(self, detector: RobustBaselineDetector) -> None:
        self._detector = detector

    def assess(self, event: NetworkEvent) -> AnomalyAssessment:
        result = self._detector.score(event.metrics)
        if result.anomaly:
            reason = "telemetry_deviates_from_baseline; operator_review_required"
        else:
            reason = "no_threshold_exceedance; continue_existing_monitoring"
        return AnomalyAssessment(
            event_id=event.event_id,
            nf_id=event.nf_id,
            anomaly=result.anomaly,
            score=result.score,
            threshold=result.threshold,
            model_version=result.model_version,
            reason=reason,
        )

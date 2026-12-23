#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Cross-NF advisory analysis agent.
"""

from collections.abc import Iterable

from security_hub.models import AnomalyAssessment, NetworkSignal


class NetworkAnalysisAgent:
    """Combine local findings into an advisory cross-NF signal."""

    def analyze(
        self, assessments: Iterable[AnomalyAssessment]
    ) -> NetworkSignal:
        anomalous_nfs = tuple(
            sorted({item.nf_id for item in assessments if item.anomaly})
        )
        if len(anomalous_nfs) >= 2:
            recommendation = (
                "Review correlated alerts across network functions; "
                "do not auto-apply policy changes."
            )
        elif anomalous_nfs:
            recommendation = (
                "Review the local anomaly with the owning NF; "
                "do not auto-apply policy changes."
            )
        else:
            recommendation = "No cross-NF anomaly signal; continue monitoring."
        return NetworkSignal(anomalous_nfs, recommendation)

#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Tests for the human-reviewed agents.
"""

from datetime import datetime, timezone
from dataclasses import replace
from unittest import TestCase

from security_hub.agents import (
    CapabilityTranslatorAgent,
    GovernanceAgent,
    IntentCoordinatorAgent,
    LocalInferenceAgent,
    NetworkAnalysisAgent,
    PlacementPolicy,
)
from security_hub.ml.detector import RobustBaselineDetector
from security_hub.ml.features import FEATURE_NAMES
from security_hub.models import (
    ComputeClass,
    DeadlineClass,
    Intent,
    IntentScope,
    NetworkEvent,
    Principal,
)


def baseline_rows() -> list[dict[str, float]]:
    return [
        {
            "request_rate_per_s": 100 + offset,
            "error_rate": 0.01,
            "latency_ms": 30 + offset,
            "auth_failures_per_min": 0,
            "resource_utilization": 0.4,
            "unique_peers_per_min": 8,
        }
        for offset in range(5)
    ]


class AgentTests(TestCase):
    def test_local_inference_reports_anomaly_without_enforcing_action(self) -> None:
        detector = RobustBaselineDetector.fit(baseline_rows())
        agent = LocalInferenceAgent(detector)
        event = NetworkEvent(
            event_id="e-1",
            occurred_at=datetime.now(timezone.utc),
            nf_id="amf-a",
            metrics={
                **baseline_rows()[2],
                "auth_failures_per_min": 120,
            },
        )

        assessment = agent.assess(event)

        self.assertTrue(assessment.anomaly)
        self.assertTrue(assessment.reason.endswith("operator_review_required"))

    def test_governance_denies_unverified_or_out_of_scope_principals(self) -> None:
        agent = GovernanceAgent({"operator-issuer"}, {"anomaly.detect"})
        principal = Principal(
            identity="agent-1",
            issuer="operator-issuer",
            verified=False,
            capabilities=frozenset({"anomaly.detect"}),
            targets=frozenset({"amf-a"}),
        )

        self.assertEqual(
            agent.authorize(principal, "anomaly.detect", "amf-a").reason,
            "identity_not_verified",
        )
        verified = replace(principal, verified=True)
        self.assertEqual(
            agent.authorize(verified, "anomaly.detect", "smf-b").reason,
            "target_outside_principal_scope",
        )

    def test_intent_planning_is_authorized_and_never_executable(self) -> None:
        governance = GovernanceAgent({"operator-issuer"}, {"anomaly.detect"})
        coordinator = IntentCoordinatorAgent(governance, PlacementPolicy())
        intent = Intent(
            "i-1",
            "anomaly.detect",
            IntentScope.LOCAL_NF,
            DeadlineClass.SHORT,
            True,
            ComputeClass.SUFFICIENT,
            "amf-a",
        )
        principal = Principal(
            "agent-1",
            "operator-issuer",
            True,
            frozenset({"anomaly.detect"}),
            frozenset({"amf-a"}),
        )

        decision, plan = coordinator.plan(intent, principal)

        self.assertEqual(decision.outcome.value, "allow")
        self.assertIsNotNone(plan)
        self.assertEqual(plan.placement.host, "nf_local")
        self.assertTrue(plan.human_approval_required)
        self.assertFalse(plan.executable)

    def test_placement_uses_shared_subsystem_for_wider_scope(self) -> None:
        intent = Intent(
            "i-2",
            "network.analyze",
            IntentScope.NETWORK_WIDE,
            DeadlineClass.EXTENDED,
            False,
            ComputeClass.SUFFICIENT,
            "operator-network",
        )

        self.assertEqual(
            PlacementPolicy().select(intent).host, "separate_ai_subsystem"
        )

    def test_cross_nf_analysis_is_advisory_and_deduplicates_nfs(self) -> None:
        agent = NetworkAnalysisAgent()
        model = RobustBaselineDetector.fit(baseline_rows())
        assess = LocalInferenceAgent(model).assess

        def event(event_id: str, nf_id: str) -> NetworkEvent:
            return NetworkEvent(
                event_id,
                datetime.now(timezone.utc),
                nf_id,
                {**baseline_rows()[2], "auth_failures_per_min": 120},
            )

        signal = agent.analyze(
            [
                assess(event("e1", "amf-a")),
                assess(event("e2", "amf-a")),
                assess(event("e3", "smf-a")),
            ]
        )

        self.assertEqual(signal.anomalous_nfs, ("amf-a", "smf-a"))
        self.assertIn("do not auto-apply", signal.recommendation)

    def test_translator_only_emits_authorized_read_only_request(self) -> None:
        governance = GovernanceAgent({"operator-issuer"}, {"telemetry.read"})
        agent = CapabilityTranslatorAgent(governance)
        principal = Principal(
            "agent-1",
            "operator-issuer",
            True,
            frozenset({"telemetry.read"}),
            frozenset({"amf-a"}),
        )
        request = agent.translate(
            principal,
            "telemetry.query",
            "amf-a",
            {"metric": "latency_ms", "window": "5m"},
        )

        self.assertTrue(request.read_only)
        self.assertEqual(request.target, "amf-a")
        with self.assertRaisesRegex(ValueError, "capability is not registered"):
            agent.translate(principal, "network.modify", "amf-a", {"action": "change"})
        with self.assertRaisesRegex(PermissionError, "target_outside_principal_scope"):
            agent.translate(
                principal,
                "telemetry.query",
                "smf-b",
                {"metric": "latency_ms", "window": "5m"},
            )

    def test_feature_set_remains_fixed_and_complete(self) -> None:
        self.assertEqual(len(FEATURE_NAMES), 6)
        with self.assertRaisesRegex(ValueError, "missing required metrics"):
            RobustBaselineDetector.fit([{"latency_ms": 10}, {"latency_ms": 11}])

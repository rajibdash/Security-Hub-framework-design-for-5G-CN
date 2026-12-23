#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Intent coordination agent producing non-executable plans.
"""

from security_hub.agents.governance import GovernanceAgent
from security_hub.agents.placement import PlacementPolicy
from security_hub.models import (
    AgentPlan,
    AuthorizationDecision,
    DecisionOutcome,
    Intent,
    Placement,
    Principal,
)


class IntentCoordinatorAgent:
    """Interpret authorized intents and return plans without executing network actions."""

    def __init__(
        self, governance: GovernanceAgent, placement_policy: PlacementPolicy
    ) -> None:
        self._governance = governance
        self._placement_policy = placement_policy

    def plan(
        self, intent: Intent, principal: Principal
    ) -> tuple[AuthorizationDecision, AgentPlan | None]:
        decision = self._governance.authorize(
            principal, intent.capability, intent.target
        )
        if decision.outcome is DecisionOutcome.DENY:
            return decision, None

        placement: Placement = self._placement_policy.select(intent)
        plan = AgentPlan(
            intent_id=intent.intent_id,
            placement=placement,
            recommendation=(
                f"Run {intent.capability} in {placement.host}; validate the result "
                "against NF procedures and operator policy before any action."
            ),
        )
        return decision, plan

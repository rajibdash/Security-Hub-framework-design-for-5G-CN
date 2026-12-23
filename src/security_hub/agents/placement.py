#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Task-property-based inference placement policy.
"""

from security_hub.models import (
    ComputeClass,
    DeadlineClass,
    Intent,
    IntentScope,
    Placement,
)


class PlacementPolicy:
    """Select local or shared inference using task properties, not a fixed latency."""

    def select(self, intent: Intent) -> Placement:
        if (
            intent.scope is IntentScope.LOCAL_NF
            and intent.deadline is DeadlineClass.SHORT
            and intent.requires_current_nf_context
            and intent.compute is ComputeClass.SUFFICIENT
        ):
            return Placement(
                "nf_local",
                "short-deadline task has current NF context and sufficient local compute",
            )
        return Placement(
            "separate_ai_subsystem",
            "task scope, deadline, context location, or compute favors shared processing",
        )

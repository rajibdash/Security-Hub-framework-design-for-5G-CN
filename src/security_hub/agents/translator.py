#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Translate approved capabilities to read-only telemetry requests.
"""

from collections.abc import Mapping

from security_hub.agents.governance import GovernanceAgent
from security_hub.models import DecisionOutcome, Principal, ServiceRequest


class CapabilityTranslatorAgent:
    """Translate approved capabilities to fixed, read-only telemetry request shapes."""

    _CAPABILITIES = {
        "telemetry.query": (
            "telemetry.read",
            frozenset({"metric", "window"}),
        ),
        "security_events.query": (
            "security_events.read",
            frozenset({"category", "window"}),
        ),
    }

    def __init__(self, governance: GovernanceAgent) -> None:
        self._governance = governance

    def translate(
        self,
        principal: Principal,
        capability: str,
        target: str,
        parameters: Mapping[str, str],
    ) -> ServiceRequest:
        capability_spec = self._CAPABILITIES.get(capability)
        if capability_spec is None:
            raise ValueError("capability is not registered")
        required_grant, allowed_parameters = capability_spec
        if not target.strip():
            raise ValueError("target must be non-empty")
        decision = self._governance.authorize(principal, required_grant, target)
        if decision.outcome is DecisionOutcome.DENY:
            raise PermissionError(decision.reason)
        if not isinstance(parameters, Mapping) or not parameters:
            raise ValueError("parameters do not match the registered read-only schema")
        if set(parameters) - allowed_parameters:
            raise ValueError("parameters do not match the registered read-only schema")
        if any(not isinstance(value, str) or not value.strip() for value in parameters.values()):
            raise ValueError("parameter values must be non-empty strings")
        return ServiceRequest(capability, target, dict(parameters), read_only=True)

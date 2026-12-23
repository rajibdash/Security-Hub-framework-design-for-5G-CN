#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Deterministic, deny-by-default authorization agent.
"""

from security_hub.models import AuthorizationDecision, DecisionOutcome, Principal


class GovernanceAgent:
    """Deterministic, deny-by-default authorization over verified identity inputs."""

    def __init__(
        self,
        trusted_issuers: set[str],
        allowed_capabilities: set[str],
        policy_version: str = "security-hub-policy-v1",
    ) -> None:
        if not trusted_issuers or not allowed_capabilities:
            raise ValueError("trusted issuers and allowed capabilities must be configured")
        self._trusted_issuers = frozenset(trusted_issuers)
        self._allowed_capabilities = frozenset(allowed_capabilities)
        self._policy_version = policy_version

    def authorize(
        self, principal: Principal, capability: str, target: str
    ) -> AuthorizationDecision:
        if not principal.identity.strip() or not principal.verified:
            return self._deny("identity_not_verified")
        if principal.issuer not in self._trusted_issuers:
            return self._deny("issuer_not_trusted")
        if capability not in self._allowed_capabilities:
            return self._deny("capability_not_allowed_by_policy")
        if capability not in principal.capabilities:
            return self._deny("capability_not_granted_to_principal")
        if target not in principal.targets:
            return self._deny("target_outside_principal_scope")
        return AuthorizationDecision(
            DecisionOutcome.ALLOW, "policy_allow", self._policy_version
        )

    def _deny(self, reason: str) -> AuthorizationDecision:
        return AuthorizationDecision(DecisionOutcome.DENY, reason, self._policy_version)

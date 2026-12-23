#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Shared data models for events, intents, plans, and decisions.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from math import isfinite
from typing import Mapping


class DecisionOutcome(str, Enum):
    ALLOW = "allow"
    DENY = "deny"


class IntentScope(str, Enum):
    LOCAL_NF = "local_nf"
    NETWORK_WIDE = "network_wide"


class DeadlineClass(str, Enum):
    SHORT = "short"
    EXTENDED = "extended"


class ComputeClass(str, Enum):
    SUFFICIENT = "sufficient"
    CONSTRAINED = "constrained"


@dataclass(frozen=True)
class Principal:
    identity: str
    issuer: str
    verified: bool
    capabilities: frozenset[str]
    targets: frozenset[str]

    def __post_init__(self) -> None:
        if not self.identity.strip() or not self.issuer.strip():
            raise ValueError("principal identity and issuer must be non-empty")
        if not isinstance(self.verified, bool):
            raise ValueError("principal verification status must be boolean")
        if any(not item.strip() for item in self.capabilities | self.targets):
            raise ValueError("principal capabilities and targets must be non-empty strings")


@dataclass(frozen=True)
class AuthorizationDecision:
    outcome: DecisionOutcome
    reason: str
    policy_version: str


@dataclass(frozen=True)
class Intent:
    intent_id: str
    capability: str
    scope: IntentScope
    deadline: DeadlineClass
    requires_current_nf_context: bool
    compute: ComputeClass
    target: str

    def __post_init__(self) -> None:
        if any(not value.strip() for value in (self.intent_id, self.capability, self.target)):
            raise ValueError("intent id, capability, and target must be non-empty")


@dataclass(frozen=True)
class Placement:
    host: str
    reason: str


@dataclass(frozen=True)
class AgentPlan:
    intent_id: str
    placement: Placement
    recommendation: str
    human_approval_required: bool = True
    executable: bool = False


@dataclass(frozen=True)
class NetworkEvent:
    event_id: str
    occurred_at: datetime
    nf_id: str
    metrics: Mapping[str, float]

    def __post_init__(self) -> None:
        if not self.event_id.strip() or not self.nf_id.strip():
            raise ValueError("event_id and nf_id must be non-empty")
        if self.occurred_at.tzinfo is None or self.occurred_at.utcoffset() is None:
            raise ValueError("occurred_at must include a timezone")
        if not self.metrics:
            raise ValueError("metrics must not be empty")
        for name, value in self.metrics.items():
            if (
                not name.strip()
                or isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not isfinite(value)
            ):
                raise ValueError("metric names must be non-empty and values finite numbers")
            if value < 0:
                raise ValueError(f"metric {name!r} must not be negative")


@dataclass(frozen=True)
class AnomalyAssessment:
    event_id: str
    nf_id: str
    anomaly: bool
    score: float
    threshold: float
    model_version: str
    reason: str


@dataclass(frozen=True)
class NetworkSignal:
    anomalous_nfs: tuple[str, ...]
    recommendation: str


@dataclass(frozen=True)
class ServiceRequest:
    capability: str
    target: str
    parameters: Mapping[str, str]
    read_only: bool = True

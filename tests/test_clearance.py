#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Tests for the device clearance agent and gateway (legacy extra).
"""

import copy
import random
import unittest

try:
    from security_hub.agents.device_agent import RANSecurityAIAgent
    from security_hub.gateway.core_gateway import FiveGCoreAIDomainGateway
except ModuleNotFoundError as error:
    if error.name not in {"cryptography", "river"}:
        raise
    raise unittest.SkipTest("requires the optional legacy extra") from error

ATTACK = {
    "rsrp_dbm": -52.0,
    "sinr_db": 4.5,
    "rrc_latency_ms": 95.0,
    "packet_jitter_ms": 28.0,
    "prb_utilization": 0.98,
}


def normal(rng: random.Random) -> dict[str, float]:
    return {
        "rsrp_dbm": rng.uniform(-88.0, -82.0),
        "sinr_db": rng.uniform(18.0, 24.0),
        "rrc_latency_ms": rng.uniform(10.0, 16.0),
        "packet_jitter_ms": rng.uniform(1.0, 3.5),
        "prb_utilization": rng.uniform(0.30, 0.55),
    }


class ClearanceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rng = random.Random(7)
        self.agent = RANSecurityAIAgent("gNB-test")
        self.gateway = FiveGCoreAIDomainGateway()
        self.gateway.register_device_public_key("gNB-test", self.agent.public_key_pem)

    def train(self) -> None:
        for _ in range(60):
            self.agent.continuous_train(normal(self.rng))

    def token(self) -> dict:
        approved, token = self.agent.generate_signed_clearance_token(normal(self.rng))
        self.assertTrue(approved)
        return token

    def test_untrained_agent_fails_closed(self) -> None:
        self.assertFalse(self.agent.generate_signed_clearance_token(ATTACK)[0])

    def test_normal_is_cleared_once_and_replay_is_rejected(self) -> None:
        self.train()
        token = self.token()
        self.assertTrue(self.gateway.verify_and_grant_clearance(token)[0])
        granted, message = self.gateway.verify_and_grant_clearance(token)
        self.assertFalse(granted)
        self.assertIn("nonce", message)

    def test_tampering_is_caught_by_the_signature(self) -> None:
        self.train()
        token = copy.deepcopy(self.token())
        token["payload"]["trust_score"] = 0.99
        granted, message = self.gateway.verify_and_grant_clearance(token)
        self.assertFalse(granted)
        self.assertIn("signature", message)

    def test_malformed_tokens_are_rejected_without_crashing(self) -> None:
        self.train()
        bad_signature = {**self.token(), "signature_hex": "not-hex"}
        self.assertFalse(self.gateway.verify_and_grant_clearance(bad_signature)[0])
        for timestamp in (None, "yesterday", "2026-01-01T00:00:00"):
            token = copy.deepcopy(self.token())
            token["payload"]["timestamp"] = timestamp
            self.assertFalse(self.gateway.verify_and_grant_clearance(token)[0])

    def test_attack_and_non_finite_telemetry_are_blocked(self) -> None:
        self.train()
        self.assertFalse(self.agent.generate_signed_clearance_token(ATTACK)[0])
        broken = {**normal(self.rng), "sinr_db": float("nan")}
        self.assertFalse(self.agent.generate_signed_clearance_token(broken)[0])

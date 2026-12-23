#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: To run E2E simulation and continuous learning, 
Run this script to test normal onboarding, continuous model 
adaptation, spoofed RF/DDoS anomaly blocking, and 
cryptographic signature tamper detection (Integrity Test).
"""

import json
import random

from security_hub.agents.device_agent import RANSecurityAIAgent
from security_hub.gateway.core_gateway import FiveGCoreAIDomainGateway


def generate_normal_5g_telemetry() -> dict:
    return {
        "rsrp_dbm": random.uniform(-88.0, -82.0),
        "sinr_db": random.uniform(18.0, 24.0),
        "rrc_latency_ms": random.uniform(10.0, 16.0),
        "packet_jitter_ms": random.uniform(1.0, 3.5),
        "prb_utilization": random.uniform(0.30, 0.55),
    }


def generate_anomalous_5g_telemetry() -> dict:
    # Simulates a rogue base station / signaling storm attack
    return {
        "rsrp_dbm": -52.0,  # Suspiciously high power (rogue cell)
        "sinr_db": 4.5,  # High interference
        "rrc_latency_ms": 95.0,  # Control-plane flooding
        "packet_jitter_ms": 28.0,
        "prb_utilization": 0.98,
    }


if __name__ == "__main__":
    # Initialize 5G Core Gateway and RAN Edge AI Agent
    core_gateway = FiveGCoreAIDomainGateway(min_required_trust=0.72)
    ran_agent = RANSecurityAIAgent(
        device_id="gNB-SE-Kallhall-001", trust_threshold=0.70
    )

    # Provision public key into 5G Core Registry
    core_gateway.register_device_public_key(
        ran_agent.device_id, ran_agent.public_key_pem
    )

    print("--- Phase 1: Continuous Training on Baseline 5G RAN Traffic ---")
    for _ in range(60):
        sample = generate_normal_5g_telemetry()
        ran_agent.continuous_train(sample, is_verified_benign=True)
    print(f"Model incrementally trained on {ran_agent.samples_trained} samples.")

    print("\n--- Phase 2: Legitimate Device Requesting AI Domain Clearance ---")
    live_sample = generate_normal_5g_telemetry()
    approved, token_or_err = ran_agent.generate_signed_clearance_token(
        live_sample
    )
    if approved:
        granted, message = core_gateway.verify_and_grant_clearance(
            token_or_err
        )
        print(
            f"Agent Trust Score: {token_or_err['payload']['trust_score']} ->"
            f" Core Response: {message}"
        )
        # Feed back verified traffic into continuous learning loop
        ran_agent.continuous_train(live_sample, is_verified_benign=granted)

    print("\n--- Phase 3: Tampered Payload (Cryptographic Integrity Test) ---")
    # Use a fresh token: a spent nonce would be rejected before the signature check
    approved, token_or_err = ran_agent.generate_signed_clearance_token(
        generate_normal_5g_telemetry()
    )
    if approved:
        tampered_request = json.loads(json.dumps(token_or_err))
        tampered_request["payload"]["trust_score"] = 0.99  # Attacker alters score
        granted, message = core_gateway.verify_and_grant_clearance(
            tampered_request
        )
        print(f"Tamper Test Core Response: {message}")

    print("\n--- Phase 4: Anomalous RF/Signaling Behavior Blocked by AI Agent ---")
    attack_sample = generate_anomalous_5g_telemetry()
    approved, result = ran_agent.generate_signed_clearance_token(attack_sample)
    print(f"Attack Request Approved by Agent? {approved} | Details: {result}")
    # Ensure poisoned attack traffic is NOT fed into continuous training
    ran_agent.continuous_train(attack_sample, is_verified_benign=False)

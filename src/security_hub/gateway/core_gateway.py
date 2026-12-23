#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: This module simulates the 5G Core Security Anchor 
or 'AI Domain Ingress Gateway'. It validates the cryptographic 
signature, isolates devices with invalid signatures, prevents replay 
attacks via nonces, checks token freshness, and enforces minimum 
AI trust scores.
"""

from datetime import datetime, timezone
import json
from typing import Dict, Set, Tuple

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec


class FiveGCoreAIDomainGateway:
    """5G Core Security Gateway protecting the AI Domain (NWDAF / RIC / Core AI)."""

    def __init__(
        self, min_required_trust: float = 0.72, max_token_age_sec: int = 30
    ):
        self.min_required_trust = min_required_trust
        self.max_token_age_sec = max_token_age_sec
        self.registered_devices: Dict[str, ec.EllipticCurvePublicKey] = {}
        self.used_nonces: Set[str] = set()

    def register_device_public_key(
        self, device_id: str, public_key_pem: bytes
    ) -> None:
        """Onboards a 5G RAN node or UE public key into the Core registry."""
        public_key = serialization.load_pem_public_key(public_key_pem)
        self.registered_devices[device_id] = public_key

    def verify_and_grant_clearance(
        self, signed_request: Dict
    ) -> Tuple[bool, str]:
        """Verifies ECDSA signature, replay protection, and behavioral trust score."""
        payload = signed_request.get("payload", {})
        signature_hex = signed_request.get("signature_hex", "")
        device_id = payload.get("device_id")

        # 1. Verify device registration
        if device_id not in self.registered_devices:
            return (
                False,
                f"REJECTED: Unregistered 5G device '{device_id}'.",
            )

        # 2. Replay attack protection (Nonce check)
        nonce = payload.get("nonce")
        if not nonce or nonce in self.used_nonces:
            return (
                False,
                "REJECTED: Duplicate or missing nonce (Replay Attack detected).",
            )

        # 3. Timestamp freshness check
        try:
            token_time = datetime.fromisoformat(payload["timestamp"])
            age = (datetime.now(timezone.utc) - token_time).total_seconds()
        except (KeyError, TypeError, ValueError):
            return False, "REJECTED: Missing or malformed timestamp."
        if age > self.max_token_age_sec or age < -5:
            return (
                False,
                f"REJECTED: Token expired or clock skew ({age:.1f}s).",
            )

        # 4. Cryptographic ECDSA signature verification
        canonical_bytes = json.dumps(
            payload, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")
        public_key = self.registered_devices[device_id]

        try:
            public_key.verify(
                bytes.fromhex(signature_hex),
                canonical_bytes,
                ec.ECDSA(hashes.SHA256()),
            )
        except (InvalidSignature, TypeError, ValueError):
            return (
                False,
                "REJECTED: Cryptographic ECDSA signature verification failed!",
            )

        # 5. Enforce AI Behavioral Trust policy, need more strict check about the trusted device score to give clearance
        # maybe device ID sig will be registered with new AI security policy changed during the network state change 
        if payload.get("trust_score", 0.0) < self.min_required_trust:
            return (
                False,
                f"REJECTED: Trust score {payload['trust_score']} below Core policy.",
            )

        self.used_nonces.add(nonce)
        return (
            True,
            f"CLEARED: Access granted to 5G AI Domain slice '{payload['target_ai_domain_slice']}'.",
        )

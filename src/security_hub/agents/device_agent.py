#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: This module implements the AI Agent running on the gNodeB / Edge UE.
"""

from datetime import datetime, timezone
import hashlib
import json
import math
import secrets
from typing import Dict, Tuple

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from river import preprocessing


class RANSecurityAIAgent:
    """AI Security Agent for 5G Edge/RAN nodes.

    Evaluates behavioral trust via streaming ML, generates ECDSA signatures for
    5G Core AI Domain access, and continuously updates its model.
    """

    MIN_TRAINING_SAMPLES = 20
    COLD_START_TRUST = 0.0
    MAX_NORMAL_DEVIATION = 3.0

    def __init__(self, device_id: str, trust_threshold: float = 0.70):
        self.device_id = device_id
        self.trust_threshold = trust_threshold

        # Generate device cryptographic keypair (in production, load from TPM / Secure Enclave)
        self._private_key = ec.generate_private_key(ec.SECP256R1())
        self.public_key_pem = self._private_key.public_key().public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )

        # Online / Continuous Learning baseline: streaming mean and variance per
        # metric, scored by the largest deviation from the learned behavior.
        self.model = preprocessing.StandardScaler()
        self.samples_trained = 0

    def extract_telemetry_features(
        self, raw_telemetry: Dict[str, float]
    ) -> Dict[str, float]:
        """Normalizes 5G RAN radio and transport metrics for inference."""
        return {
            "rsrp_dbm": float(raw_telemetry["rsrp_dbm"]),
            "sinr_db": float(raw_telemetry["sinr_db"]),
            "rrc_latency_ms": float(raw_telemetry["rrc_latency_ms"]),
            "packet_jitter_ms": float(raw_telemetry["packet_jitter_ms"]),
            "prb_utilization": float(raw_telemetry["prb_utilization"]),
        }

    def evaluate_trust_score(self, features: Dict[str, float]) -> float:
        """Returns a behavioral trust score between 0.0 (anomalous) and 1.0 (trusted)."""
        if self.samples_trained < self.MIN_TRAINING_SAMPLES:
            # Fail closed: no clearance before a benign baseline exists
            return self.COLD_START_TRUST
        if not all(math.isfinite(value) for value in features.values()):
            return 0.0

        deviation = 0.0
        for name, z_score in self.model.transform_one(features).items():
            if self.model.vars[name] == 0:
                # A constant metric has no spread, so any change is unexplained
                if features[name] != self.model.means[name]:
                    return 0.0
                continue
            deviation = max(deviation, abs(z_score))
        if deviation <= self.MAX_NORMAL_DEVIATION:
            return 1.0
        return round(self.MAX_NORMAL_DEVIATION / deviation, 4)

    def continuous_train(
        self, raw_telemetry: Dict[str, float], is_verified_benign: bool = True
    ) -> None:
        """Incrementally updates the AI model on streaming 5G telemetry.

        Only updates weights on verified benign traffic to prevent model
        poisoning.
        """
        if not is_verified_benign:
            return

        features = self.extract_telemetry_features(raw_telemetry)
        self.model.learn_one(features)
        self.samples_trained += 1

    def generate_signed_clearance_token(
        self, raw_telemetry: Dict[str, float], target_slice: str = "eMBB-AI-01"
    ) -> Tuple[bool, Dict]:
        """Evaluates trust and generates an ECDSA-signed security clearance payload."""
        features = self.extract_telemetry_features(raw_telemetry)
        trust_score = self.evaluate_trust_score(features)

        if trust_score < self.trust_threshold:
            return False, {
                "status": "DENIED_LOCAL_AGENT",
                "reason": (
                    f"Behavioral trust ({trust_score}) below threshold"
                    f" ({self.trust_threshold})"
                ),
                "device_id": self.device_id,
            }

        # Construct canonical attestation payload
        payload = {
            "device_id": self.device_id,
            "target_ai_domain_slice": target_slice,
            "trust_score": trust_score,
            "telemetry_digest": hashlib.sha256(
                json.dumps(features, sort_keys=True).encode()
            ).hexdigest(),
            "nonce": secrets.token_hex(16),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }

        # Canonical JSON bytes for deterministic signature verification
        canonical_bytes = json.dumps(
            payload, sort_keys=True, separators=(",", ":")
        ).encode("utf-8")

        # Sign payload using ECDSA with SHA-256
        signature_bytes = self._private_key.sign(
            canonical_bytes, ec.ECDSA(hashes.SHA256())
        )

        signed_request = {
            "payload": payload,
            "signature_hex": signature_bytes.hex(),
        }
        return True, signed_request

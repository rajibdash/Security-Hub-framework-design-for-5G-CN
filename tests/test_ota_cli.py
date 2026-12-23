#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: End-to-end tests of the OTA simulation command line.
"""

import contextlib
import io
import json
import tempfile
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

from security_hub.simulation.ota.cli import main

ROOT = Path(__file__).resolve().parents[1]


def run_cli(*, attack: dict, protection: str, deadline_ms: float = 100) -> dict:
    scenario = json.loads((ROOT / "examples" / "ota_packet_scenario.json").read_text())
    scenario["traffic"]["packets_per_run"] = 40
    scenario["attack"].update(attack)
    scenario["protection"]["mode"] = protection
    scenario["receiver"]["delivery_deadline_ms"] = deadline_ms
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / "scenario.json"
        path.write_text(json.dumps(scenario))
        argv = [
            "security-hub-run-ota", str(path), "--demo-context", "--no-pacing",
            "--output-dir", directory,
            "--model", str(ROOT / "models" / "ota-simulation-anomaly-v1.json"),
        ]
        output = io.StringIO()
        with patch("sys.argv", argv), contextlib.redirect_stdout(output):
            main()
    return json.loads(output.getvalue())


PAIR = {
    "family": "checksum_payload",
    "total_flipped_bits": 2,
    "target": "acceleration_exponent_lsb",
}
NONE = {"family": "none", "total_flipped_bits": 0, "target": None}


class OtaCliTests(TestCase):
    def test_every_protection_mode_completes_with_an_assessment(self) -> None:
        for mode in ("cipher_only", "cipher_nia", "cipher_shuffle"):
            with self.subTest(mode=mode):
                result = run_cli(attack=PAIR, protection=mode)
                self.assertEqual(result["state"], "COMPLETED")
                self.assertTrue(result["advisory_assessment"]["anomaly"])
                self.assertFalse(result["advisory_assessment"]["executable"])

    def test_integrity_mode_rejects_every_injected_packet(self) -> None:
        metrics = run_cli(attack=PAIR, protection="cipher_nia")["metrics"]
        self.assertEqual(metrics["disposition_counts"]["pdcp_integrity_reject"], 40)
        self.assertIsNone(metrics["rates"]["conditional_mutation_rate"])

    def test_control_run_is_delivered_and_not_assessed(self) -> None:
        result = run_cli(attack=NONE, protection="cipher_nia")
        self.assertEqual(
            result["metrics"]["disposition_counts"]["accepted_unchanged"], 40
        )
        self.assertIsNone(result["advisory_assessment"]["anomaly"])

    def test_missed_deadline_is_a_timeout(self) -> None:
        metrics = run_cli(attack=NONE, protection="cipher_only", deadline_ms=0.1)[
            "metrics"
        ]
        self.assertEqual(metrics["disposition_counts"]["delivery_timeout"], 40)

#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Tests for the OTA experiment runner and reporting.
"""

import json
import tempfile
from pathlib import Path
from unittest import TestCase

from security_hub.simulation.ota import (
    ExperimentRunner,
    PacketModelAdapter,
    PrivateContext,
    ScenarioConfig,
)
from security_hub.simulation.ota.config import ScenarioConfigurationError
from security_hub.simulation.ota.packets import BASELINE_LAYOUT, build_packet
from security_hub.simulation.ota.reporting import (
    LocalJsonlSink,
    persist_and_export,
    sanitized_hub_event,
)


def scenario(*, protection: str = "cipher_only", packets: int = 4) -> ScenarioConfig:
    return ScenarioConfig.from_mapping(
        {
            "schema_version": 1,
            "scenario_id": f"test-{protection}",
            "tier": "packet_model",
            "mode": "controlled_mutation",
            "traffic": {
                "profile": "ipv4_udp_float3_be_v1",
                "packets_per_run": packets,
                "interval_ms": 0,
                "distribution": "fixed_float3",
                "seed": 11,
            },
            "attack": {
                "family": "checksum_payload",
                "total_flipped_bits": 2,
                "target": "acceleration_exponent_lsb",
                "seed": 12,
            },
            "protection": {
                "mode": protection,
                "private_context_ref": "lab-test-context",
            },
            "channel": {"model": "noiseless", "seed": 13},
            "receiver": {
                "delivery_deadline_ms": 100,
                "schema_policy": "finite_float3",
            },
            "output": {"lab_only": True, "retain_raw_iq": False},
        }
    )


def context() -> PrivateContext:
    return PrivateContext(b"c" * 32, b"i" * 32, b"s" * 32, "lab-test-context")


class OtaSimulationTests(TestCase):
    def test_cipher_only_accepts_deterministic_modified_fixture(self) -> None:
        report = ExperimentRunner().run(
            scenario(), context(), run_id="cipher-only", enforce_pacing=False
        )
        counts = report.metrics["disposition_counts"]
        self.assertEqual(report.state, "COMPLETED")
        self.assertEqual(counts["accepted_modified"], 4)
        self.assertEqual(report.metrics["rates"]["accepted_mutation_rate"], 1.0)
        self.assertEqual(report.metrics["rates"]["targeted_mutation_rate"], 1.0)
        self.assertEqual(report.metrics["publication_gates"]["minimum_packet_count"], False)

    def test_cipher_nia_rejects_without_recalculating_tag(self) -> None:
        report = ExperimentRunner().run(
            scenario(protection="cipher_nia"),
            context(),
            run_id="cipher-nia",
            enforce_pacing=False,
        )
        self.assertEqual(
            report.metrics["disposition_counts"]["pdcp_integrity_reject"], 4
        )
        self.assertEqual(report.metrics["disposition_counts"]["accepted_modified"], 0)

    def test_shuffle_breaks_nominal_field_alignment(self) -> None:
        report = ExperimentRunner().run(
            scenario(protection="cipher_shuffle", packets=8),
            context(),
            run_id="cipher-shuffle",
            enforce_pacing=False,
        )
        self.assertEqual(report.metrics["disposition_counts"]["accepted_modified"], 0)
        self.assertGreaterEqual(
            report.metrics["disposition_counts"]["transport_reject"]
            + report.metrics["disposition_counts"]["application_schema_reject"],
            1,
        )

    def test_pdu_mutation_region_uses_sdu_offsets(self) -> None:
        adapter = PacketModelAdapter()
        config = scenario()
        adapter.validate_capabilities(config)
        adapter.reset_session(context())
        try:
            pdu = adapter.protect(build_packet(), 0)
            self.assertEqual(pdu.sdu_offset_bytes, 3)
            self.assertEqual(pdu.sdu_length_bytes, BASELINE_LAYOUT.sdu_length_bytes)
            self.assertEqual(len(pdu.wire), 43)
        finally:
            adapter.close()

    def test_report_export_is_sanitized_and_deduplicated(self) -> None:
        report = ExperimentRunner().run(
            scenario(packets=2),
            context(),
            run_id="export-test",
            enforce_pacing=False,
        )
        event = sanitized_hub_event(report)
        serialized = json.dumps(event)
        self.assertNotIn("mutation_positions", serialized)
        self.assertNotIn("lab-test-context", serialized)
        self.assertNotIn("cipher_key", serialized)
        self.assertEqual(event["environment"], "simulation")
        with tempfile.TemporaryDirectory() as directory:
            sink_path = Path(directory) / "events.jsonl"
            first = persist_and_export(
                report, directory, LocalJsonlSink(sink_path), attempts=1
            )
            second = persist_and_export(
                report, directory, LocalJsonlSink(sink_path), attempts=1
            )
            self.assertEqual(first["state"], "published")
            self.assertEqual(second["state"], "published")
            self.assertEqual(len(sink_path.read_text(encoding="utf-8").splitlines()), 1)

    def test_configuration_rejects_fallback_and_waveform_requests(self) -> None:
        base = scenario().to_mapping()
        base["tier"] = "nr_loopback"
        with self.assertRaisesRegex(
            ScenarioConfigurationError, "no fallback is allowed"
        ):
            ScenarioConfig.from_mapping(base)
        base = scenario().to_mapping()
        base["mode"] = "waveform_impairment"
        with self.assertRaisesRegex(
            ScenarioConfigurationError, "not implemented"
        ):
            ScenarioConfig.from_mapping(base)

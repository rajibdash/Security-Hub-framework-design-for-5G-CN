"""
Author: Rajib Dash
Description: OTA experiment execution lifecycle.
"""

from __future__ import annotations

import hashlib
import json
import time
import uuid

from .adapters import (
    PacketModelAdapter,
    PrivateContext,
    ProtectedPdu,
    StackAdapter,
)
from .attacks import AttackPlanner
from .config import ScenarioConfig
from .outcomes import ExperimentReport, OutcomeLedger
from .packets import build_packet, decode_float3, flip_bits, hamming_distance
from .traffic import TrafficGenerator


class ExperimentRunError(RuntimeError):
    def __init__(self, message: str, failure_record: dict[str, object]) -> None:
        super().__init__(message)
        self.failure_record = failure_record


class ExperimentRunner:
    """Run one isolated packet-model scenario; no live network integration."""

    def __init__(self, adapter: StackAdapter | None = None) -> None:
        self._adapter = adapter or PacketModelAdapter()

    def run(
        self,
        scenario: ScenarioConfig,
        private_context: PrivateContext,
        *,
        run_id: str | None = None,
        enforce_pacing: bool = True,
    ) -> ExperimentReport:
        scenario.validate()
        selected_run_id = run_id or uuid.uuid4().hex
        if not selected_run_id.strip():
            raise ValueError("run_id must be non-empty")
        config_hash = hashlib.sha256(
            json.dumps(
                scenario.to_mapping(), sort_keys=True, separators=(",", ":")
            ).encode()
        ).hexdigest()
        planner = AttackPlanner(scenario.attack)
        ledger = OutcomeLedger(selected_run_id, scenario.scenario_id)
        completed = 0
        try:
            self._adapter.validate_capabilities(scenario)
            self._adapter.reset_session(private_context)
            baseline = self._verify_baseline(scenario)
            traffic = TrafficGenerator(scenario.traffic)
            next_send = time.monotonic()
            for fixture in traffic.generate(start_id=1):
                if enforce_pacing:
                    delay = next_send - time.monotonic()
                    if delay > 0:
                        time.sleep(delay)
                next_send = max(time.monotonic(), next_send) + (
                    scenario.traffic.interval_ms / 1000
                )

                protected = self._adapter.protect(fixture.sdu, fixture.packet_id)
                begin = protected.sdu_offset_bytes
                end = begin + protected.sdu_length_bytes
                if (
                    begin < 0
                    or protected.sdu_length_bytes != len(fixture.sdu)
                    or end > len(protected.wire)
                ):
                    raise ValueError("adapter supplied an invalid mutation region")
                plan = planner.select(fixture.packet_id)
                original_region = protected.wire[begin:end]
                mutated_region = flip_bits(original_region, plan.positions)
                actual_flips = hamming_distance(original_region, mutated_region)
                if actual_flips != plan.requested_flips:
                    raise RuntimeError("mutation hook did not apply every requested flip")
                attacked = ProtectedPdu(
                    wire=protected.wire[:begin]
                    + mutated_region
                    + protected.wire[end:],
                    sdu_offset_bytes=begin,
                    sdu_length_bytes=protected.sdu_length_bytes,
                    packet_id=protected.packet_id,
                    context_ref=protected.context_ref,
                )
                if (
                    attacked.wire[:begin] != protected.wire[:begin]
                    or attacked.wire[end:] != protected.wire[end:]
                ):
                    raise RuntimeError("mutation changed a non-SDU PDU region")
                ledger.begin(
                    fixture,
                    plan.positions,
                    plan.target_fields,
                    actual_flips,
                )
                received = self._adapter.transmit_and_receive(
                    attacked,
                    scenario.receiver.delivery_deadline_ms / 1000,
                )
                ledger.finalize(
                    fixture.packet_id,
                    received,
                    mode=scenario.mode,
                    protection=scenario.protection.mode,
                )
                completed += 1
            if ledger.pending_count:
                raise RuntimeError("outstanding packets remained after the run drain")
            return ExperimentReport.completed(
                run_id=selected_run_id,
                scenario_id=scenario.scenario_id,
                tier=scenario.tier,
                config_hash=config_hash,
                baseline=baseline,
                records=ledger.records,
            )
        except Exception as error:
            if isinstance(error, ExperimentRunError):
                raise
            failure = {
                "schema_version": 1,
                "run_id": selected_run_id,
                "scenario_id": scenario.scenario_id,
                "state": "FAILED",
                "error_type": type(error).__name__,
                "message": str(error),
                "completed_packets": completed,
                "incomplete_packets": scenario.traffic.packets_per_run - completed,
                "config_hash": config_hash,
            }
            raise ExperimentRunError(
                f"scenario {scenario.scenario_id!r} failed: {error}", failure
            ) from error
        finally:
            self._adapter.close()

    def _verify_baseline(self, scenario: ScenarioConfig) -> dict[str, object]:
        scenario_sdu = build_packet()
        pdu = self._adapter.protect(scenario_sdu, packet_id=0)
        received = self._adapter.transmit_and_receive(
            pdu, deadline_s=1.0
        )
        if (
            received.final_stage != "application_accepted"
            or received.delivered_payload != scenario_sdu
            or decode_float3(scenario_sdu) != (300.0, 25.0, 2.0)
        ):
            raise RuntimeError("noiseless no-attack baseline did not round-trip exactly")
        return {
            "profile": "ipv4_udp_float3_be_v1",
            "protection": scenario.protection.mode,
            "state": "passed",
            "packet_id": 0,
            "evidence_ref": received.evidence_ref,
        }

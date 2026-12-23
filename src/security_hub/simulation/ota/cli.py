"""
Author: Rajib Dash
Description: Command-line entry point for the OTA packet-model simulation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from security_hub.agents.ota_simulation import OtaSimulationAnalysisAgent
from security_hub.ml.ota_detector import OtaSimulationDetector
from security_hub.simulation.ota.adapters import PrivateContext
from security_hub.simulation.ota.config import load_scenario_json
from security_hub.simulation.ota.reporting import (
    LocalJsonlSink,
    persist_and_export,
)
from security_hub.simulation.ota.runner import ExperimentRunner


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run an isolated synthetic OTA packet-model scenario."
    )
    parser.add_argument("scenario", help="versioned JSON scenario")
    parser.add_argument(
        "--output-dir", default="artifacts/ota", help="restricted local output directory"
    )
    parser.add_argument("--run-id", help="optional deterministic run identifier")
    parser.add_argument(
        "--context-file",
        help="JSON file with hex-encoded lab-only cipher, integrity, and shuffle keys",
    )
    parser.add_argument(
        "--demo-context",
        action="store_true",
        help="use fixed non-secret arithmetic fixture keys; never use for RF/OAI work",
    )
    parser.add_argument(
        "--model",
        default="models/ota-simulation-anomaly-v1.json",
        help="validated OTA simulation model artifact",
    )
    parser.add_argument(
        "--no-pacing",
        action="store_true",
        help="run immediately while reporting that timing is not load evidence",
    )
    args = parser.parse_args()
    if bool(args.context_file) == args.demo_context:
        parser.error("provide exactly one of --context-file or --demo-context")

    scenario = load_scenario_json(args.scenario)
    context = (
        _load_context(args.context_file)
        if args.context_file
        else _demo_context(scenario.protection.private_context_ref)
    )
    report = ExperimentRunner().run(
        scenario,
        context,
        run_id=args.run_id,
        enforce_pacing=not args.no_pacing,
    )
    export = persist_and_export(
        report,
        args.output_dir,
        LocalJsonlSink(Path(args.output_dir) / "hub-events.jsonl"),
    )
    detector = OtaSimulationDetector.load(args.model)
    agent = OtaSimulationAnalysisAgent(detector)
    if report.metrics["actually_injected_packets"]:
        assessment = agent.analyze(report.to_mapping())
        advisory: dict[str, object] = {
            "anomaly": assessment.anomaly,
            "score": assessment.score,
            "threshold": assessment.threshold,
            "recommendation": assessment.recommendation,
            "executable": assessment.executable,
        }
    else:
        advisory = {
            "anomaly": None,
            "score": None,
            "threshold": detector.threshold,
            "recommendation": (
                "Not assessed: the model applies only to runs with injected packets."
            ),
            "executable": False,
        }
    print(
        json.dumps(
            {
                "run_id": report.run_id,
                "state": report.state,
                "tier": report.tier,
                "metrics": report.metrics,
                "export": export,
                "advisory_assessment": advisory,
            },
            sort_keys=True,
        )
    )


def _load_context(path: str) -> PrivateContext:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    if set(value) != {
        "cipher_key_hex",
        "integrity_key_hex",
        "shuffle_key_hex",
        "context_ref",
    }:
        raise ValueError("private context file has an unknown or incomplete schema")
    return PrivateContext(
        bytes.fromhex(value["cipher_key_hex"]),
        bytes.fromhex(value["integrity_key_hex"]),
        bytes.fromhex(value["shuffle_key_hex"]),
        str(value["context_ref"]),
    )


def _demo_context(context_ref: str) -> PrivateContext:
    def key(label: bytes) -> bytes:
        return hashlib.sha256(b"non-secret-packet-model-demo-v1:" + label).digest()

    return PrivateContext(
        key(b"cipher"),
        key(b"integrity"),
        key(b"shuffle"),
        context_ref,
    )


if __name__ == "__main__":
    main()

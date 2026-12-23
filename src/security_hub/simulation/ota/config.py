"""
Author: Rajib Dash
Description: Scenario configuration schema and validation.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Mapping


class ScenarioConfigurationError(ValueError):
    pass


@dataclass(frozen=True)
class TrafficConfig:
    profile: str
    packets_per_run: int
    interval_ms: float
    distribution: str
    seed: int


@dataclass(frozen=True)
class AttackConfig:
    family: str
    total_flipped_bits: int
    target: str | None
    seed: int


@dataclass(frozen=True)
class ProtectionConfig:
    mode: str
    private_context_ref: str


@dataclass(frozen=True)
class ChannelConfig:
    model: str
    seed: int


@dataclass(frozen=True)
class ReceiverConfig:
    delivery_deadline_ms: float
    schema_policy: str


@dataclass(frozen=True)
class OutputConfig:
    lab_only: bool
    retain_raw_iq: bool


@dataclass(frozen=True)
class ScenarioConfig:
    schema_version: int
    scenario_id: str
    tier: str
    mode: str
    traffic: TrafficConfig
    attack: AttackConfig
    protection: ProtectionConfig
    channel: ChannelConfig
    receiver: ReceiverConfig
    output: OutputConfig

    @classmethod
    def from_mapping(cls, value: Mapping[str, object]) -> ScenarioConfig:
        _require_keys(
            value,
            {
                "schema_version",
                "scenario_id",
                "tier",
                "mode",
                "traffic",
                "attack",
                "protection",
                "channel",
                "receiver",
                "output",
            },
            "scenario",
            optional={"radio"},
        )
        if "radio" in value:
            raise ScenarioConfigurationError(
                "packet_model scenarios cannot declare radio-only settings"
            )
        scenario = cls(
            schema_version=_integer(value["schema_version"], "schema_version"),
            scenario_id=_nonempty_string(value["scenario_id"], "scenario_id"),
            tier=_nonempty_string(value["tier"], "tier"),
            mode=_nonempty_string(value["mode"], "mode"),
            traffic=TrafficConfig(**_section(value, "traffic")),
            attack=AttackConfig(**_section(value, "attack")),
            protection=ProtectionConfig(**_section(value, "protection")),
            channel=ChannelConfig(**_section(value, "channel")),
            receiver=ReceiverConfig(**_section(value, "receiver")),
            output=OutputConfig(**_section(value, "output")),
        )
        scenario.validate()
        return scenario

    def validate(self) -> None:
        if self.schema_version != 1:
            raise ScenarioConfigurationError("unsupported scenario schema_version")
        if self.tier not in {"packet_model", "nr_loopback", "oai_integration"}:
            raise ScenarioConfigurationError("unknown fidelity tier")
        if self.mode not in {"controlled_mutation", "waveform_impairment"}:
            raise ScenarioConfigurationError("unknown injection mode")
        if self.mode == "waveform_impairment":
            raise ScenarioConfigurationError(
                "waveform_impairment is not implemented by the packet_model adapter"
            )
        if self.tier != "packet_model":
            raise ScenarioConfigurationError(
                f"{self.tier} requires a pinned external stack adapter; no fallback is allowed"
            )

        if self.traffic.profile != "ipv4_udp_float3_be_v1":
            raise ScenarioConfigurationError("unsupported traffic profile")
        if self.traffic.distribution not in {
            "fixed_float3",
            "varied_finite_float32",
        }:
            raise ScenarioConfigurationError("unsupported traffic distribution")
        if (
            isinstance(self.traffic.packets_per_run, bool)
            or self.traffic.packets_per_run <= 0
            or self.traffic.packets_per_run > 100_000
        ):
            raise ScenarioConfigurationError(
                "traffic.packets_per_run must be in 1..100000"
            )
        if self.traffic.interval_ms < 0:
            raise ScenarioConfigurationError(
                "traffic.interval_ms must be non-negative"
            )

        if self.attack.family not in {
            "none",
            "random_bits",
            "checksum_payload",
            "payload_payload",
        }:
            raise ScenarioConfigurationError("unknown attack family")
        flips = self.attack.total_flipped_bits
        if self.attack.family == "none":
            if flips != 0:
                raise ScenarioConfigurationError("none attack must request zero flips")
        elif self.attack.family in {"checksum_payload", "payload_payload"}:
            if flips not in {2, 4, 6, 8}:
                raise ScenarioConfigurationError(
                    "paired attacks require an even total of 2, 4, 6, or 8 flips"
                )
            if not self.attack.target:
                raise ScenarioConfigurationError("paired attacks require a target")
        elif isinstance(flips, bool) or flips <= 0 or flips > 320:
            raise ScenarioConfigurationError(
                "random_bits must request 1..320 distinct flips"
            )

        if self.protection.mode not in {
            "cipher_only",
            "cipher_nia",
            "cipher_shuffle",
            "cipher_app_auth",
        }:
            raise ScenarioConfigurationError("unknown protection mode")
        if not self.protection.private_context_ref.strip():
            raise ScenarioConfigurationError(
                "protection.private_context_ref must be non-empty"
            )
        if self.channel.model != "noiseless":
            raise ScenarioConfigurationError(
                "packet_model supports only the noiseless channel"
            )
        if self.receiver.delivery_deadline_ms <= 0:
            raise ScenarioConfigurationError(
                "receiver.delivery_deadline_ms must be positive"
            )
        if self.receiver.schema_policy != "finite_float3":
            raise ScenarioConfigurationError("unsupported receiver schema policy")
        if not isinstance(self.output.lab_only, bool) or not self.output.lab_only:
            raise ScenarioConfigurationError("output.lab_only must be true")
        if (
            not isinstance(self.output.retain_raw_iq, bool)
            or self.output.retain_raw_iq
        ):
            raise ScenarioConfigurationError("packet_model cannot retain raw I/Q")

    def to_mapping(self) -> dict[str, object]:
        return asdict(self)


def load_scenario_json(path: str | Path) -> ScenarioConfig:
    try:
        value = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise ScenarioConfigurationError(f"cannot load scenario: {error}") from error
    if not isinstance(value, dict):
        raise ScenarioConfigurationError("scenario root must be an object")
    return ScenarioConfig.from_mapping(value)


def _section(root: Mapping[str, object], name: str) -> dict[str, object]:
    value = root[name]
    if not isinstance(value, Mapping):
        raise ScenarioConfigurationError(f"{name} must be an object")
    expected = {
        "traffic": {
            "profile",
            "packets_per_run",
            "interval_ms",
            "distribution",
            "seed",
        },
        "attack": {"family", "total_flipped_bits", "target", "seed"},
        "protection": {"mode", "private_context_ref"},
        "channel": {"model", "seed"},
        "receiver": {"delivery_deadline_ms", "schema_policy"},
        "output": {"lab_only", "retain_raw_iq"},
    }[name]
    _require_keys(value, expected, name)
    section = dict(value)
    if name == "traffic":
        section["profile"] = _nonempty_string(
            section["profile"], "traffic.profile"
        )
        section["distribution"] = _nonempty_string(
            section["distribution"], "traffic.distribution"
        )
        section["packets_per_run"] = _integer(
            section["packets_per_run"], "traffic.packets_per_run"
        )
        section["interval_ms"] = _number(
            section["interval_ms"], "traffic.interval_ms"
        )
        section["seed"] = _integer(section["seed"], "traffic.seed")
    elif name == "attack":
        section["family"] = _nonempty_string(section["family"], "attack.family")
        section["total_flipped_bits"] = _integer(
            section["total_flipped_bits"], "attack.total_flipped_bits"
        )
        section["seed"] = _integer(section["seed"], "attack.seed")
        if section["target"] is not None:
            section["target"] = _nonempty_string(section["target"], "attack.target")
    elif name == "protection":
        section["mode"] = _nonempty_string(section["mode"], "protection.mode")
        section["private_context_ref"] = _nonempty_string(
            section["private_context_ref"], "protection.private_context_ref"
        )
    elif name == "channel":
        section["model"] = _nonempty_string(section["model"], "channel.model")
        section["seed"] = _integer(section["seed"], "channel.seed")
    elif name == "receiver":
        section["schema_policy"] = _nonempty_string(
            section["schema_policy"], "receiver.schema_policy"
        )
        section["delivery_deadline_ms"] = _number(
            section["delivery_deadline_ms"], "receiver.delivery_deadline_ms"
        )
    elif name == "output":
        for field in ("lab_only", "retain_raw_iq"):
            if not isinstance(section[field], bool):
                raise ScenarioConfigurationError(f"output.{field} must be boolean")
    return section


def _require_keys(
    value: Mapping[str, object],
    required: set[str],
    path: str,
    *,
    optional: set[str] | None = None,
) -> None:
    actual = set(value)
    missing = required - actual
    unknown = actual - required - (optional or set())
    if missing:
        raise ScenarioConfigurationError(
            f"{path} is missing: {', '.join(sorted(missing))}"
        )
    if unknown:
        raise ScenarioConfigurationError(
            f"{path} has unknown fields: {', '.join(sorted(unknown))}"
        )


def _integer(value: object, path: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ScenarioConfigurationError(f"{path} must be an integer")
    return value


def _number(value: object, path: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ScenarioConfigurationError(f"{path} must be a number")
    result = float(value)
    if result != result or result in {float("inf"), float("-inf")}:
        raise ScenarioConfigurationError(f"{path} must be finite")
    return result


def _nonempty_string(value: object, path: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ScenarioConfigurationError(f"{path} must be a non-empty string")
    return value

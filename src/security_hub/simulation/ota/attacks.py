"""
Author: Rajib Dash
Description: Synthetic bit-flip attack planning.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from .config import AttackConfig
from .packets import BASELINE_LAYOUT, checksum_partner


@dataclass(frozen=True)
class AttackPlan:
    family: str
    positions: tuple[int, ...]
    target_fields: tuple[str, ...] = ()

    @property
    def requested_flips(self) -> int:
        return len(self.positions)

    @property
    def injection_applied(self) -> bool:
        return bool(self.positions)


class AttackPlanner:
    """Select public, layout-derived positions without access to packet bytes."""

    _TARGET_BITS = {
        "acceleration_exponent_lsb": 8 * 37,
        "acceleration_fraction_msb": 8 * 37 + 1,
        "acceleration_sign": 8 * 36,
        "position_velocity_fraction_msb": 8 * 28 + 9,
    }

    def __init__(self, config: AttackConfig) -> None:
        self._config = config
        self._validate_target()

    def select(self, packet_id: int) -> AttackPlan:
        if self._config.family == "none":
            return AttackPlan("none", ())
        if self._config.family == "random_bits":
            rng = random.Random(self._config.seed ^ packet_id)
            positions = rng.sample(
                range(8 * BASELINE_LAYOUT.sdu_length_bytes),
                self._config.total_flipped_bits,
            )
            return AttackPlan(
                "random_bits", tuple(sorted(positions)), ("position", "velocity", "acceleration")
            )
        if self._config.family == "checksum_payload":
            return self._checksum_payload()
        return self._payload_payload()

    def _checksum_payload(self) -> AttackPlan:
        start = self._target_bit()
        positions: list[int] = []
        for offset in range(self._config.total_flipped_bits // 2):
            payload_bit = start + offset
            positions.extend((checksum_partner(payload_bit), payload_bit))
        return AttackPlan(
            "checksum_payload",
            tuple(sorted(positions)),
            (self._target_field(start),),
        )

    def _payload_payload(self) -> AttackPlan:
        start = self._target_bit()
        positions: list[int] = []
        velocity_start = start + 8 * 4
        for offset in range(self._config.total_flipped_bits // 2):
            positions.extend((start + offset, velocity_start + offset))
        return AttackPlan(
            "payload_payload",
            tuple(sorted(positions)),
            ("position", "velocity"),
        )

    def _target_bit(self) -> int:
        assert self._config.target is not None
        return self._TARGET_BITS[self._config.target]

    def _validate_target(self) -> None:
        if self._config.family == "checksum_payload":
            valid = set(self._TARGET_BITS) - {"position_velocity_fraction_msb"}
            if self._config.target not in valid:
                raise ValueError(
                    "checksum_payload target must name an acceleration bit profile"
                )
        elif self._config.family == "payload_payload":
            if self._config.target != "position_velocity_fraction_msb":
                raise ValueError(
                    "payload_payload target must be position_velocity_fraction_msb"
                )
        if self._config.total_flipped_bits > 0:
            available = tuple(range(8 * BASELINE_LAYOUT.sdu_length_bytes))
            if any(position not in available for position in self._preview_positions()):
                raise ValueError("attack positions exceed the supported layout")

    def _preview_positions(self) -> tuple[int, ...]:
        if self._config.family == "checksum_payload":
            return self._checksum_payload().positions
        if self._config.family == "payload_payload":
            return self._payload_payload().positions
        return ()

    @staticmethod
    def _target_field(bit: int) -> str:
        for field, (offset, length) in BASELINE_LAYOUT.fields.items():
            if offset * 8 <= bit < (offset + length) * 8:
                return field
        raise ValueError("target bit is outside a payload field")

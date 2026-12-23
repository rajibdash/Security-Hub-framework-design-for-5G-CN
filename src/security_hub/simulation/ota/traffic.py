"""
Author: Rajib Dash
Description: Deterministic synthetic traffic generation.
"""

from __future__ import annotations

import random
import struct
from collections.abc import Iterator

from .config import TrafficConfig
from .packets import BASELINE_LAYOUT, PacketFixture, build_packet


class TrafficGenerator:
    """Generate synthetic, finite fixtures without exposing them to the planner."""

    def __init__(self, config: TrafficConfig) -> None:
        self._config = config

    def generate(self, *, start_id: int = 1) -> Iterator[PacketFixture]:
        rng = random.Random(self._config.seed)
        for packet_id in range(start_id, start_id + self._config.packets_per_run):
            if self._config.distribution == "fixed_float3":
                values = (300.0, 25.0, 2.0)
            else:
                values = _float32_tuple(
                    (
                        rng.uniform(-1000.0, 1000.0),
                        rng.uniform(-100.0, 100.0),
                        rng.uniform(-20.0, 20.0),
                    )
                )
            yield PacketFixture(
                packet_id=packet_id,
                sdu=build_packet(values),
                values=values,
                layout=BASELINE_LAYOUT,
            )


def _float32_tuple(
    values: tuple[float, float, float],
) -> tuple[float, float, float]:
    return struct.unpack("!fff", struct.pack("!fff", *values))

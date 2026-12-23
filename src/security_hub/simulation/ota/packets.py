"""
Author: Rajib Dash
Description: Packet fixtures, checksums, and bit operations.
"""

from __future__ import annotations

import ipaddress
import math
import struct
from dataclasses import dataclass
from types import MappingProxyType
from typing import Iterable, Mapping, Sequence


class PacketFormatError(ValueError):
    """The bytes do not satisfy the selected transport profile."""


class ApplicationSchemaError(ValueError):
    """The transport-valid payload does not satisfy the application profile."""


@dataclass(frozen=True)
class PacketLayout:
    name: str
    sdu_length_bytes: int
    udp_offset_bytes: int
    udp_length_bytes: int
    checksum_offset_bytes: int
    payload_offset_bytes: int
    payload_length_bytes: int
    fields: Mapping[str, tuple[int, int]]

    @property
    def allowed_sdu_bits(self) -> range:
        return range(self.sdu_length_bytes * 8)

    def field_span(self, field: str) -> tuple[int, int]:
        try:
            return self.fields[field]
        except KeyError as error:
            raise ValueError(f"unknown packet field {field!r}") from error


BASELINE_LAYOUT = PacketLayout(
    name="ipv4_udp_float3_be_v1",
    sdu_length_bytes=40,
    udp_offset_bytes=20,
    udp_length_bytes=20,
    checksum_offset_bytes=26,
    payload_offset_bytes=28,
    payload_length_bytes=12,
    fields=MappingProxyType(
        {
            "position": (28, 4),
            "velocity": (32, 4),
            "acceleration": (36, 4),
        }
    ),
)


@dataclass(frozen=True)
class PacketFixture:
    packet_id: int
    sdu: bytes
    values: tuple[float, float, float]
    layout: PacketLayout = BASELINE_LAYOUT

    def __post_init__(self) -> None:
        if isinstance(self.packet_id, bool) or self.packet_id < 0:
            raise ValueError("packet_id must be a non-negative integer")
        if len(self.sdu) != self.layout.sdu_length_bytes:
            raise ValueError("fixture does not match the selected layout")
        if not all(math.isfinite(value) for value in self.values):
            raise ValueError("fixture values must be finite")


def folded_sum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\x00"
    total = sum(
        int.from_bytes(data[index : index + 2], "big")
        for index in range(0, len(data), 2)
    )
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return total


def internet_checksum(data: bytes) -> int:
    return (~folded_sum(data)) & 0xFFFF


def pseudoheader(src: bytes, dst: bytes, udp_length: int) -> bytes:
    return src + dst + struct.pack("!BBH", 0, 17, udp_length)


def build_packet(
    values: tuple[float, float, float] = (300.0, 25.0, 2.0),
    *,
    src_port: int = 9850,
    dst_port: int = 10001,
    src_address: str = "192.0.2.1",
    dst_address: str = "198.51.100.2",
) -> bytes:
    if not all(math.isfinite(value) for value in values):
        raise ValueError("application values must be finite")
    if not 0 < src_port <= 0xFFFF or not 0 < dst_port <= 0xFFFF:
        raise ValueError("UDP ports must be in 1..65535")

    src = ipaddress.IPv4Address(src_address).packed
    dst = ipaddress.IPv4Address(dst_address).packed
    payload = struct.pack("!fff", *values)
    udp_length = 8 + len(payload)
    udp = struct.pack("!HHHH", src_port, dst_port, udp_length, 0) + payload
    udp_checksum = internet_checksum(
        pseudoheader(src, dst, udp_length) + udp
    ) or 0xFFFF
    udp = udp[:6] + struct.pack("!H", udp_checksum) + udp[8:]
    ip = struct.pack(
        "!BBHHHBBH4s4s",
        0x45,
        0,
        20 + udp_length,
        1,
        0,
        64,
        17,
        0,
        src,
        dst,
    )
    ip = ip[:10] + struct.pack("!H", internet_checksum(ip)) + ip[12:]
    return ip + udp


def validate_baseline_transport(packet: bytes) -> None:
    layout = BASELINE_LAYOUT
    if len(packet) != layout.sdu_length_bytes:
        raise PacketFormatError("unsupported baseline packet length")
    if packet[0] != 0x45 or packet[9] != 17:
        raise PacketFormatError("unsupported IPv4 header")
    if int.from_bytes(packet[2:4], "big") != len(packet):
        raise PacketFormatError("IPv4 length mismatch")
    if int.from_bytes(packet[6:8], "big") & 0x3FFF:
        raise PacketFormatError("fragmented packet unsupported")
    if folded_sum(packet[:20]) != 0xFFFF:
        raise PacketFormatError("invalid IPv4 checksum")

    udp = packet[layout.udp_offset_bytes :]
    if int.from_bytes(udp[4:6], "big") != len(udp):
        raise PacketFormatError("UDP length mismatch")
    if udp[6:8] == b"\x00\x00":
        raise PacketFormatError("disabled UDP checksum")
    calculated = folded_sum(
        pseudoheader(packet[12:16], packet[16:20], len(udp)) + udp
    )
    if calculated != 0xFFFF:
        raise PacketFormatError("invalid UDP checksum")


def decode_float3(packet: bytes) -> tuple[float, float, float]:
    validate_baseline_transport(packet)
    values = struct.unpack("!fff", packet[BASELINE_LAYOUT.payload_offset_bytes :])
    if not all(math.isfinite(value) for value in values):
        raise ApplicationSchemaError("application value is non-finite")
    return values


def flip_bits(data: bytes, positions: Iterable[int]) -> bytes:
    selected = list(positions)
    if len(set(selected)) != len(selected):
        raise ValueError("duplicate flip positions")
    if any(
        isinstance(position, bool)
        or not isinstance(position, int)
        or position < 0
        or position >= 8 * len(data)
        for position in selected
    ):
        raise ValueError("flip position outside buffer")
    result = bytearray(data)
    for position in selected:
        result[position // 8] ^= 1 << (7 - position % 8)
    return bytes(result)


def hamming_distance(left: bytes, right: bytes) -> int:
    if len(left) != len(right):
        raise ValueError("Hamming distance requires equal-length buffers")
    return sum((a ^ b).bit_count() for a, b in zip(left, right))


def checksum_partner(payload_bit: int) -> int:
    payload_start = BASELINE_LAYOUT.payload_offset_bytes * 8
    if payload_bit < payload_start or payload_bit >= 8 * BASELINE_LAYOUT.sdu_length_bytes:
        raise ValueError("position is not in the UDP payload")
    column = (payload_bit - 8 * BASELINE_LAYOUT.udp_offset_bytes) % 16
    return 8 * BASELINE_LAYOUT.checksum_offset_bytes + column


def xor_equal(left: bytes, right: bytes) -> bytes:
    if len(left) != len(right):
        raise ValueError("XOR requires equal-length buffers")
    return bytes(a ^ b for a, b in zip(left, right))


def permute_bits(data: bytes, table: Sequence[int], *, inverse: bool = False) -> bytes:
    size = 8 * len(data)
    if len(table) != size or sorted(table) != list(range(size)):
        raise ValueError("expected a bijection over all region bits")
    result = bytearray(len(data))
    for index, destination in enumerate(table):
        source, target = (destination, index) if inverse else (index, destination)
        bit = (data[source // 8] >> (7 - source % 8)) & 1
        result[target // 8] |= bit << (7 - target % 8)
    return bytes(result)

"""
Author: Rajib Dash
Description: Socket-free packet-model protection and receive adapter.
"""

from __future__ import annotations

import hashlib
import hmac
from dataclasses import dataclass
from typing import Protocol

from .config import ScenarioConfig
from .packets import (
    BASELINE_LAYOUT,
    ApplicationSchemaError,
    PacketFormatError,
    decode_float3,
    permute_bits,
    validate_baseline_transport,
    xor_equal,
)


@dataclass(frozen=True)
class ProtectedPdu:
    wire: bytes
    sdu_offset_bytes: int
    sdu_length_bytes: int
    packet_id: int
    context_ref: str


@dataclass(frozen=True)
class ReceiveResult:
    delivered_payload: bytes | None
    final_stage: str
    evidence_ref: str
    latency_ms: float = 0.25
    attempt_count: int = 1


class StackAdapter(Protocol):
    def validate_capabilities(self, scenario: ScenarioConfig) -> None: ...

    def reset_session(self, private_context: PrivateContext) -> None: ...

    def protect(self, sdu: bytes, packet_id: int) -> ProtectedPdu: ...

    def transmit_and_receive(
        self, pdu: ProtectedPdu, deadline_s: float
    ) -> ReceiveResult: ...

    def close(self) -> None: ...


@dataclass(frozen=True)
class PrivateContext:
    cipher_key: bytes
    integrity_key: bytes
    shuffle_key: bytes
    context_ref: str

    def __post_init__(self) -> None:
        for name, key in (
            ("cipher_key", self.cipher_key),
            ("integrity_key", self.integrity_key),
            ("shuffle_key", self.shuffle_key),
        ):
            if not isinstance(key, bytes) or len(key) < 16:
                raise ValueError(f"{name} must contain at least 16 bytes")
        if not self.context_ref.strip():
            raise ValueError("context_ref must be non-empty")


class AdapterCapabilityError(RuntimeError):
    pass


class PacketModelAdapter:
    """Arithmetic-only PDCP fixture; it does not implement NEA, NIA, or PHY."""

    PDCP_HEADER_BYTES = 3
    MAC_I_BYTES = 4
    LATENCY_MS = 0.25  # Fixed synthetic delivery latency, not a measurement

    def __init__(self) -> None:
        self._scenario: ScenarioConfig | None = None
        self._context: PrivateContext | None = None
        self._protected_ids: set[int] = set()
        self._received_ids: set[int] = set()
        self._closed = False

    def validate_capabilities(self, scenario: ScenarioConfig) -> None:
        scenario.validate()
        if scenario.protection.mode == "cipher_app_auth":
            raise AdapterCapabilityError(
                "cipher_app_auth requires the separate authenticated-payload profile"
            )
        if scenario.protection.mode not in {
            "cipher_only",
            "cipher_nia",
            "cipher_shuffle",
        }:
            raise AdapterCapabilityError("unsupported packet-model protection mode")
        self._scenario = scenario

    def reset_session(self, private_context: PrivateContext) -> None:
        if self._scenario is None:
            raise RuntimeError("validate_capabilities must run before reset_session")
        if private_context.context_ref != self._scenario.protection.private_context_ref:
            raise ValueError("private context reference does not match the scenario")
        self._context = private_context
        self._protected_ids = set()
        self._received_ids = set()
        self._closed = False

    def protect(self, sdu: bytes, packet_id: int) -> ProtectedPdu:
        self._ready()
        if (
            isinstance(packet_id, bool)
            or not isinstance(packet_id, int)
            or packet_id < 0
            or packet_id > 0xFFFFFF
        ):
            raise ValueError("packet_id must fit an unsigned 24-bit COUNT")
        if packet_id in self._protected_ids:
            raise ValueError("COUNT reused for a newly protected PDU")
        validate_baseline_transport(sdu)
        decode_float3(sdu)
        header = packet_id.to_bytes(self.PDCP_HEADER_BYTES, "big")
        stream = _hmac_stream(
            self._context.cipher_key,
            b"packet-model-cipher-v1",
            header,
            len(sdu),
        )
        protected = xor_equal(sdu, stream)
        if self._scenario.protection.mode == "cipher_shuffle":
            protected = permute_bits(protected, _keyed_permutation(
                self._context.shuffle_key, header, len(protected) * 8
            ))
        wire = header + protected
        if self._scenario.protection.mode == "cipher_nia":
            tag = hmac.new(
                self._context.integrity_key,
                b"packet-model-nia-v1" + wire,
                hashlib.sha256,
            ).digest()[: self.MAC_I_BYTES]
            wire += tag
        self._protected_ids.add(packet_id)
        assert self._context is not None
        return ProtectedPdu(
            wire=wire,
            sdu_offset_bytes=self.PDCP_HEADER_BYTES,
            sdu_length_bytes=BASELINE_LAYOUT.sdu_length_bytes,
            packet_id=packet_id,
            context_ref=self._context.context_ref,
        )

    def transmit_and_receive(
        self, pdu: ProtectedPdu, deadline_s: float
    ) -> ReceiveResult:
        self._ready()
        if deadline_s <= 0:
            raise ValueError("delivery deadline must be positive")
        assert self._scenario is not None and self._context is not None
        if pdu.context_ref != self._context.context_ref:
            return ReceiveResult(None, "pdcp_state_reject", "packet-model:context")
        if pdu.packet_id not in self._protected_ids:
            return ReceiveResult(None, "pdcp_state_reject", "packet-model:unknown-count")
        if pdu.packet_id in self._received_ids:
            return ReceiveResult(None, "pdcp_state_reject", "packet-model:duplicate")

        begin = self.PDCP_HEADER_BYTES
        end = begin + BASELINE_LAYOUT.sdu_length_bytes
        if (
            pdu.sdu_offset_bytes != begin
            or pdu.sdu_length_bytes != BASELINE_LAYOUT.sdu_length_bytes
            or len(pdu.wire) < end
            or pdu.wire[:begin] != pdu.packet_id.to_bytes(begin, "big")
        ):
            return ReceiveResult(None, "pdcp_state_reject", "packet-model:state")
        expected_length = end
        if self._scenario.protection.mode == "cipher_nia":
            expected_length += self.MAC_I_BYTES
        if len(pdu.wire) != expected_length:
            return ReceiveResult(None, "pdcp_state_reject", "packet-model:length")

        protected = pdu.wire[begin:end]
        if self._scenario.protection.mode == "cipher_nia":
            expected = hmac.new(
                self._context.integrity_key,
                b"packet-model-nia-v1" + pdu.wire[:end],
                hashlib.sha256,
            ).digest()[: self.MAC_I_BYTES]
            if not hmac.compare_digest(expected, pdu.wire[end:]):
                return ReceiveResult(
                    None, "pdcp_integrity_reject", f"packet-model:{pdu.packet_id}"
                )
        if self._scenario.protection.mode == "cipher_shuffle":
            protected = permute_bits(
                protected,
                _keyed_permutation(
                    self._context.shuffle_key,
                    pdu.packet_id.to_bytes(begin, "big"),
                    len(protected) * 8,
                ),
                inverse=True,
            )

        stream = _hmac_stream(
            self._context.cipher_key,
            b"packet-model-cipher-v1",
            pdu.packet_id.to_bytes(begin, "big"),
            len(protected),
        )
        plaintext = xor_equal(protected, stream)
        try:
            decode_float3(plaintext)
        except PacketFormatError:
            self._received_ids.add(pdu.packet_id)
            return ReceiveResult(
                None, "transport_reject", f"packet-model:{pdu.packet_id}"
            )
        except ApplicationSchemaError:
            self._received_ids.add(pdu.packet_id)
            return ReceiveResult(
                None, "application_schema_reject", f"packet-model:{pdu.packet_id}"
            )
        self._received_ids.add(pdu.packet_id)
        if self.LATENCY_MS > deadline_s * 1000:
            return ReceiveResult(
                None, "delivery_timeout", f"packet-model:{pdu.packet_id}"
            )
        return ReceiveResult(
            delivered_payload=plaintext,
            final_stage="application_accepted",
            evidence_ref=f"packet-model:{pdu.packet_id}",
            latency_ms=self.LATENCY_MS,
        )

    def close(self) -> None:
        self._closed = True
        self._context = None

    def _ready(self) -> None:
        if self._scenario is None or self._context is None or self._closed:
            raise RuntimeError("adapter session is not active")


def _hmac_stream(key: bytes, domain: bytes, count: bytes, length: int) -> bytes:
    output = bytearray()
    block = 0
    while len(output) < length:
        output.extend(
            hmac.new(
                key,
                domain + count + block.to_bytes(4, "big"),
                hashlib.sha256,
            ).digest()
        )
        block += 1
    return bytes(output[:length])


def _keyed_permutation(key: bytes, count: bytes, size: int) -> list[int]:
    if size <= 0 or size > 0xFFFFFFFF:
        raise ValueError("permutation size is outside the supported range")
    table = list(range(size))
    random_values = _rejection_values(key, count)
    iterator = iter(random_values)
    for index in range(size - 1, 0, -1):
        upper = index + 1
        limit = (1 << 32) - ((1 << 32) % upper)
        sample = next(iterator)
        while sample >= limit:
            sample = next(iterator)
        swap = sample % upper
        table[index], table[swap] = table[swap], table[index]
    return table


def _rejection_values(key: bytes, count: bytes):
    block = 0
    while True:
        output = hmac.new(
            key,
            b"packet-model-shuffle-v1" + count + block.to_bytes(4, "big"),
            hashlib.sha256,
        ).digest()
        block += 1
        for offset in range(0, len(output), 4):
            yield int.from_bytes(output[offset : offset + 4], "big")

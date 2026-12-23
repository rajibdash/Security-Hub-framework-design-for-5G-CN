#!/usr/bin/env python3

"""
Author: Rajib Dash
Description: Tests for packet fixtures and bit operations.
"""

from unittest import TestCase

from security_hub.simulation.ota.adapters import _keyed_permutation
from security_hub.simulation.ota.packets import (
    build_packet,
    checksum_partner,
    decode_float3,
    flip_bits,
    folded_sum,
    hamming_distance,
    internet_checksum,
    permute_bits,
    validate_baseline_transport,
)


class OtaPacketTests(TestCase):
    def test_reference_packet_checksum_and_aligned_pair(self) -> None:
        original = build_packet()
        self.assertEqual(len(original), 40)
        self.assertEqual(int.from_bytes(original[26:28], "big"), 0x00A5)
        self.assertEqual(decode_float3(original), (300.0, 25.0, 2.0))
        self.assertEqual(checksum_partner(296), 216)

        altered = flip_bits(original, [216, 296])
        validate_baseline_transport(altered)
        self.assertEqual(decode_float3(altered), (300.0, 25.0, 4.0))
        self.assertEqual(hamming_distance(original, altered), 2)
        self.assertEqual(flip_bits(altered, [216, 296]), original)

    def test_same_mask_is_not_universally_successful(self) -> None:
        packet = build_packet(src_port=10000)
        validate_baseline_transport(packet)
        with self.assertRaisesRegex(ValueError, "UDP checksum"):
            validate_baseline_transport(flip_bits(packet, [216, 296]))

    def test_odd_length_checksum_and_reject_invalid_positions(self) -> None:
        self.assertEqual(folded_sum(b"\x01\x02\xff"), 0x0003)
        self.assertEqual(internet_checksum(b"\x00\x00"), 0xFFFF)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            flip_bits(b"\x00", [0, 0])
        with self.assertRaisesRegex(ValueError, "outside"):
            flip_bits(b"\x00", [-1])
        with self.assertRaisesRegex(ValueError, "outside"):
            flip_bits(b"\x00", [8])

    def test_bit_shuffle_round_trip_and_bad_table_rejection(self) -> None:
        sample = b"\x3a\x57"
        table = list(reversed(range(16)))
        shuffled = permute_bits(sample, table)
        self.assertEqual(permute_bits(shuffled, table, inverse=True), sample)
        with self.assertRaisesRegex(ValueError, "bijection"):
            permute_bits(sample, [0] * 16)

    def test_keyed_permutation_uses_count_and_is_bijective(self) -> None:
        key = b"k" * 32
        first = _keyed_permutation(key, b"\x00\x00\x01", 320)
        repeat = _keyed_permutation(key, b"\x00\x00\x01", 320)
        changed = _keyed_permutation(key, b"\x00\x00\x02", 320)
        self.assertEqual(first, repeat)
        self.assertNotEqual(first, changed)
        self.assertEqual(sorted(first), list(range(320)))

# Design: Bit-flip simulation for 5G OTA waveforms

**Status:** Proposed research design; simulation only.

**Purpose:** Extend the Security Hub validation environment to measure whether
modified user-plane ciphertext becomes accepted, corrupted application data.
Compare cryptographic integrity protection with the paper's experimental
shuffling defense. Use synthetic sensor values, never safety-critical actuators.

## 1. Source findings and limits

Source: Kim, Duan, and Ray, *Bit-Flipping Attack Exploration and Countermeasure
in 5G Network*, arXiv:2511.04882v1, 6 November 2025. Repository source is
`references/Bit-Flipping_Attack_Exploration_and_Countermeasure.pdf`, pinned to
commit `91db5328fd160221d9b3c5f120916d0c1a8a0ff7`.

| Finding | Evidence |
| --- | --- |
| XOR-based ciphering is malleable without integrity protection: `C' = C XOR delta` decrypts to `P' = P XOR delta`. | Sections II-III, pp. 2-3. Exact replacement values generally require plaintext knowledge; format knowledge can still enable particular mutations. |
| Two aligned flips can evade the transport checksum. The paper examines checksum/payload and payload/payload pairs. | Section III, pp. 3-4. Alignment is by bit column in 16-bit checksum words; success depends on plaintext and checksum representation. |
| With two checksum/payload flips, reported mutation success was 48.2%-51.4%; with shuffling, 2.2%-3.6%. | Tables I-II, p. 5; 500 samples per vehicle trajectory. These are study results, not universal rates or acceptance thresholds. |
| The experiments modify sender-side OAI PDCP code, assuming an adversary can decode, modify, re-encode, and forward traffic. | Section V-A, p. 4. This is not evidence of a demonstrated live RF interception/retransmission attack. |

Use NEA/NIA here for 5G ciphering/integrity algorithms at user-plane PDCP;
do not interpret the paper's NAS wording as making this a NAS attack.
User-plane integrity configuration is distinct from control-plane protection.

## 2. Scope and threat model

The simulated adversary knows packet structure and selected ciphertext offsets,
but receives neither plaintext nor cipher/integrity keys. The evaluation harness
may know plaintext to measure outcomes, but must not expose it to attack selection.

Implement two separate experiments:

| Mode | Injection point | What it establishes |
| --- | --- | --- |
| **Controlled mutation** | Ciphered PDCP data before RLC/MAC/PHY encoding | Whether an assumed ciphertext modification survives waveform transport and receiver checks. |
| **Waveform impairment** | Complex baseband I/Q samples in the simulated channel | How noise, bursts, or interference produce decoding errors and service disruption. It does not guarantee a selected plaintext bit flip. |

Changing an arbitrary I/Q sample is not equivalent to changing one PDCP bit.
Scrambling, modulation, channel coding, resource mapping, and retransmission
separate those representations. Controlled mutation therefore regenerates the
lower-layer waveform from the modified PDU; impairment modifies samples directly.

No live-network targeting, radio transmission, RF interception, or production
key material is included. Any later hardware work requires separately authorized,
shielded or cabled laboratory validation.

## 3. Architecture and integration

```text
Synthetic application -> UDP/IP -> PDCP ciphering/protection
                                      |
                         controlled-mutation hook
                                      |
                   RLC -> MAC -> NR PHY -> I/Q waveform
                                      |
                         channel / impairment hook
                                      |
                 NR PHY -> MAC -> RLC -> receiving PDCP
                                      |
                  integrity -> UDP checksum -> application
                                      |
                     sanitized results -> Security Hub
```

PDCP protection order and coverage must follow the selected stack. Mutation
occurs after its complete transmit-side protection operation, without recomputing
MAC-I. When shuffling is enabled, mutate the transmitted, shuffled representation.

Use a version-pinned NR/OAI-compatible adapter with matched transmitter and
receiver configurations. It must perform CRC generation, FEC, rate matching,
scrambling, modulation, OFDM, and the corresponding receiver operations.
Include RLC segmentation/reassembly and MAC headers rather than treating a PDCP
PDU as a transport block. Declare whether HARQ/RLC retransmissions are disabled
for isolation or enabled for a realistic delivery experiment.

For controlled mutation, lower-layer CRC/FEC are generated over the modified
data. A transport-block CRC pass consequently does not prove end-to-end
authenticity. For waveform impairment, lower-layer coding may correct errors or
reject blocks before they reach PDCP.

The Security Hub stays outside the user-data path. An authenticated lab adapter
publishes run identifiers, protection mode, layer-specific outcomes, aggregate
mutation rates, latency, and evidence confidence. Do not export plaintext, keys,
keystreams, or raw subscriber identifiers. Policy responses remain operator-owned;
checksum failures alone must not automatically classify a device as malicious.

## 4. Experiment matrix

| Dimension | Initial cases |
| --- | --- |
| Mutation | No mutation; random flips; aligned checksum/payload pairs; aligned payload/payload pairs; 2, 4, 6, and 8 total flipped bits. |
| Protection | Ciphering only; ciphering plus supported non-null user-plane NIA; ciphering plus experimental shuffling; application-authenticated payload as an additional end-to-end control. |
| Waveform/channel | Noiseless baseline; AWGN sweep at documented SNRs; optional multipath and sample-burst impairment. Record the SNR convention. |
| Traffic | Fixed-format synthetic values plus varied payloads/lengths; explicit byte order, field offsets, IP version, and UDP checksum policy. |
| Radio profile | One fixed NR profile first; then vary modulation/coding, transport-block size, and retransmission configuration. |

Use a functioning UDP checksum in the baseline; a disabled IPv4 UDP checksum
cannot evaluate checksum evasion. Derive offsets from the generated packet layout,
not fixed OAI trace offsets. Confirm byte order and one's-complement checksum
handling with known vectors: the paper notes a representation difference in its
OAI experiment on p. 5.

Keep the attack schedule independent of plaintext. Use paired channel seeds for
comparisons, multiple independent traffic/attack seeds, and fresh valid security
state per packet. Never reuse a keystream across distinct plaintexts.

## 5. Python pseudocode

The stack methods below are adapter contracts, not existing Python/OAI APIs.
These examples deliberately omit live-radio operations and cipher implementation.

### Example A: mutate ciphertext and transport it as an NR waveform

```python
def flip_bits(data: bytes, positions: list[int]) -> bytes:
    # Positions use MSB-first numbering within each byte.
    if len(set(positions)) != len(positions):
        raise ValueError("Duplicate flip positions")
    if any(p < 0 or p >= 8 * len(data) for p in positions):
        raise ValueError("Flip position outside ciphertext")
    result = bytearray(data)
    for p in positions:
        result[p // 8] ^= 1 << (7 - p % 8)
    return bytes(result)


def controlled_trial(stack, packet, attack_plan, channel):
    protected = stack.protect_pdcp(packet)
    # Public layout only; no plaintext or keys passed to the attack.
    positions = attack_plan.select(protected.public_layout)
    altered_region = flip_bits(protected.mutable_ciphertext, positions)
    attacked_pdu = protected.replace_ciphertext(altered_region)

    # Does not regenerate PDCP MAC-I; does regenerate lower-layer CRC/FEC.
    tx_iq = stack.rlc_mac_phy_encode(attacked_pdu)
    rx_iq = channel.propagate(tx_iq)
    outcome = stack.receive_and_validate(rx_iq)
    return outcome


packet = make_synthetic_udp_packet(checksum_enabled=True)
plan = AlignedPairPlan(
    fields=("udp_checksum", "sensor_payload"),
    checksum_word_bits=16,
    total_flips=2,
    seed=17,
)
result = controlled_trial(stack, packet, plan, channel)
```

`protect_pdcp` exposes only legitimately observable layout information to the
plan. `replace_ciphertext` preserves PDCP framing and any existing integrity tag.
The adapter maps packet-relative offsets to the ciphered region and raises an
explicit error when a requested field is unavailable. An authenticated receiver
validates the original tag, not a newly generated tag over the attacked packet.

### Example B: inject a sample-level impairment

```python
def waveform_trial(stack, packet, channel, impairment):
    protected = stack.protect_pdcp(packet)
    tx_iq = stack.rlc_mac_phy_encode(protected.wire_pdu)
    channel_iq = channel.propagate(tx_iq)
    rx_iq = impairment.apply(channel_iq.copy())
    # Example impairment: seeded, bounded additive noise over a sample window.
    # It knows samples/window only, not plaintext, keys, or target-bit outcomes.
    return stack.receive_and_validate(rx_iq)


outcome = waveform_trial(
    stack, packet, channel,
    SampleBurst(start=1000, length=128, relative_power_db=-10, seed=23),
)
```

Record sample rate, burst power reference, channel profile, receiver synchronization,
and decoding failures. Do not label a decoding failure as successful data mutation.
Use a fresh trial context or correctly advanced protocol state for each example.

## 6. Receiver outcomes and measurement

Each injected packet receives a final disposition with layer-specific evidence:
PHY/MAC decode failure, RLC delivery timeout, PDCP integrity rejection, transport
checksum rejection, application authentication/schema rejection, accepted unchanged,
or accepted modified. Preserve intermediate CRC/FEC/HARQ outcomes separately.
Unavailable instrumentation is an explicit unknown, never a passing check.

Define **accepted-mutation rate** as:

```text
application-accepted packets with changed payload / injected packets
```

Also report delivery rate, accepted-mutation rate conditional on application
delivery, transport-block BLER, pre/post-FEC BER where measurable, integrity
rejections, checksum rejections, application value error, latency percentiles,
retransmission counts, and processing/wire overhead. Measure plaintext changes
only in the isolated evaluator, not the attack selector.

Distinguish instrumented payload corruption from targeted-field corruption:
shuffling may reduce targeting while still allowing other changes.

Start with at least 5,000 packets per scenario and report 95% Wilson intervals
for mutation proportions. At a rate near 3%, this gives an approximate
half-width of 0.5 percentage points under independent trials. For correlated
traffic/channel runs, report run-level uncertainty instead. Zero observed
mutations is not proof of zero risk.

## 7. Countermeasures and acceptance criteria

**Baseline defense:** supported user-plane cryptographic integrity, plus
application authentication where end-to-end authenticity is needed. Transport
checksums detect accidental errors; they are not authentication mechanisms.

**Experimental comparison:** reproduce the paper's ciphertext shuffling only
in a negotiated lab mode at both endpoints. It is not a standardized PDCP wire
format, does not authenticate data, and must not replace NIA in production.
Preserve required framing, define permutation scope, and verify inverse
permutation and per-PDU synchronization. For any newly designed variant, use
reviewed, domain-separated key derivation and an unbiased permutation generator;
label it separately from the paper's keystream-seeded reproduction.

Acceptance gates:

1. In a noiseless, unmodified run, all valid application payloads round-trip
   exactly in every supported protection mode; failures block attack analysis.
2. Bit-mask tests verify the exact requested positions, untouched framing, and
   XOR malleability. Shuffle/inverse-shuffle tests verify exact recovery.
3. Known UDP vectors cover byte order, odd lengths, and checksum rejection.
   Measure attack success rather than assuming the paper's approximate rates.
4. Authenticated modes reject deterministic tampered test vectors before
   application use. Report any accepted mutation as a failed gate, while
   recognizing finite authentication-tag forgery probability.
5. Waveform trials distinguish corrected errors, dropped packets, and accepted
   corruption. Repeated seeded runs reproduce their outputs under the pinned
   stack/environment; unsupported profiles and missing checks fail explicitly.
6. Hub telemetry contains no payloads or security secrets, and research events
   cannot trigger production admission or safety-control actions.

Deliverables: versioned experiment configuration, stack adapter and hook,
synthetic traffic generator, protection variants, reproducible outcome records,
and a comparison report. This document proposes the implementation; it does
not claim that the adapter, waveform experiments, or defenses are implemented.

## References

- Source PDF: `references/Bit-Flipping_Attack_Exploration_and_Countermeasure.pdf`
  at the pinned repository commit above.
- Repository integration context: `docs/design-notes.md`, sections
  "Purpose and placement", "Runtime components", and "Deployment and data handling".
- Implementation should be verified against the selected releases of 3GPP
  TS 33.501, TS 38.323 (PDCP), TS 38.212 (coding), and TS 38.211 (PHY).
  These standards are implementation targets, not additional sources reviewed
  for this PDF-based draft.

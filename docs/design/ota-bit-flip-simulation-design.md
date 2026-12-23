<h1 align="center">Software design: Bit-flip simulation for 5G OTA waveforms</h1>

**Status:** Implementation proposal, not a live RF attack demonstration. Only the
`packet_model` tier is implemented; see [Section 13](#13-phase-one-implementation-and-validation-notes). All experiments use synthetic data in an isolated software
lab. RF/radio transmission, production credentials, and actuator control are out of scope.

**Audience:** Software designers implementing the experiment runner, packet
mutation logic, NR/OAI adapter, and Security Hub telemetry integration. The design does
not include input from external stakeholders.

**Design objective:** Determine when modifications of encrypted user-plane
traffic become application-accepted data corruption, and separately measure
how __waveform impairments__ cause correction, packet loss, or corruption. Compare
ciphering alone, user-plane integrity, and the paper's experimental shuffling defense.

**Reading path:** Sections 1-3 explain the paper and attack mechanics.
4-8 define software contracts and executable algorithm examples. 9-12 define
execution, reporting, and implementation gates.

## 1. Source evidence and what this design adds

Source: *Bit-Flipping Attack Exploration and Countermeasure in 5G Network*, arXiv:2511.04882v1, 6 November 2025.
The [repository PDF](../../references/research/Bit-Flipping_Attack_Exploration_and_Countermeasure.pdf) is reviewed at commit 
`81fe413f1e5e4c3fae4dcfd160c6628cc3598f8b`, blob `bafcf89924fe1ed61e9b584d1c26662a1610e8e2`.

The paper assumes an adversary can intercept a physical-layer signal, reconstruct
PDCP ciphertext, modify selected bits, then re-encode and forward the result
(Section III-A, p. 3). Its actual experiments insert modifications in the
**sender's OAI PDCP implementation** (Section V-A, p. 4). They do not establish
the synchronization, scheduling, RF access, or timing feasibility of that
over-the-air adversary.

| Paper evidence | Software design consequence |
| --- | --- |
| XOR ciphering preserves a bit mask through decryption (Section II, p. 2). | Mutate ciphered bytes after PDCP protection, without knowing the key. |
| UDP/TCP checksum checks can accept paired, aligned modifications (Section III, pp. 3-4). | Build a real UDP checksum oracle and derive bit alignment from packet layout. |
| Payload-field success depends on plaintext bit relationships (Section V-B, p. 5). | Use varied traffic; do not assume 50% success for every dataset or field. |
| Secret, per-message shuffling reduces reliable field targeting (Section IV, p. 4). | Implement a matched experimental sender/receiver transform, with explicit permutation scope. |
| OAI tests use NGSIM vehicle values, 500 data points per trajectory (Section V, pp. 4-5). | Separate paper reproduction from larger software validation and NR waveform experiments. |

### 1.1 Complete reported result summary

Rates below are fractions of 500 samples for each vehicle experiment. They are
reference measurements, **not guaranteed rates or software acceptance criteria**.

| Vehicle | Defense | 2 flipped bits | 4 flipped bits | 6 flipped bits | 8 flipped bits |
| --- | --- | --- | --- | --- | --- |
| 1 | Ciphering, no NIA | 0.514 | 0.280 | 0.110 | 0.064 |
| 2 | Ciphering, no NIA | 0.482 | 0.258 | 0.090 | 0.034 |
| 3 | Ciphering, no NIA | 0.482 | 0.284 | 0.108 | 0.054 |
| 1 | Ciphering + shuffling | 0.036 | 0.004 | 0.000 | 0.002 |
| 2 | Ciphering + shuffling | 0.022 | 0.008 | 0.000 | 0.000 |
| 3 | Ciphering + shuffling | 0.028 | 0.004 | 0.002 | 0.000 |

Tables I-II, p. 5, use checksum/payload attacks. Table III reports these
two-bit cases for Vehicle 4:

| Fields changed | Reported rate |
| --- | --- |
| Checksum and acceleration | 0.530 |
| Acceleration and velocity sign | 0.412 |
| Acceleration and velocity exponent | 0.276 |
| Acceleration and velocity mantissa | 0.436 |

The paper observes an approximate `2^(-n/2)` trend for `n` checksum/payload
flips. Its shuffling estimate for two flips is `(1/16) * (1/2) = 1/32`,
assuming effectively random bit-column alignment and suitable bit independence.
Neither estimate is a security proof. Zero successes in 500 samples does not
mean zero residual risk.

The demonstrations use `(position, velocity, acceleration) = (300.0, 25.0, 2.0)`.
One accepted checksum/payload mutation changes acceleration to `4.0`; a separate
payload/payload mutation changes position and velocity to `268.0` and `27.0`
(Section V-A and Figures 6-7, pp. 5-6). This guide's packet examples are new,
explicitly specified software fixtures, not a reconstruction of those captures.

### 1.2 Terminology and boundaries

| Term | Meaning in this implementation |
| --- | --- |
| UE / gNB / 5GC | User equipment / radio base station / 5G core. |
| SDU / PDU | A layer's input service data unit / output protocol data unit. An IP packet is the PDCP SDU in the baseline profile. |
| PDCP | Packet Data Convergence Protocol; user-plane ciphering and optional integrity terminate at UE and gNB, not at the Security Hub. |
| RLC / MAC | Radio Link Control / Medium Access Control; segment, schedule, multiplex, and deliver PDCP data. |
| NEA / NIA / MAC-I | 5G ciphering / integrity algorithms / the 32-bit integrity tag. Here these refer to user-plane PDCP, not a NAS attack. |
| CRC / FEC / HARQ | Cyclic redundancy check / forward error correction / retransmission with soft combining. None authenticates application data. |
| I/Q / OFDM / LLR | Complex baseband samples / orthogonal frequency-division multiplexing / soft bit-decision log-likelihood ratios. |
| Oracle | Isolated evaluator with original data, used only to score results; never available to the attack selector. |

Ciphering supplies confidentiality; a UDP checksum supplies accidental-error
detection; integrity supplies cryptographic modification detection. Keep these
three functions distinct. Control-plane integrity policy is not changed here.

## 2. Requirements and experiment boundaries

| ID | Required behavior |
| --- | --- |
| R1 | Run without attack first; verify exact end-to-end delivery in a noiseless supported profile. |
| R2 | Produce a validated packet layout and explicit, distinct bit positions; reject invalid or unsupported layouts. |
| R3 | Keep plaintext, keys, permutation, and oracle outcomes out of attack-selection inputs. |
| R4 | Mutate only the configured transmitted region after PDCP protection; never regenerate MAC-I or application tags afterward. |
| R5 | Distinguish ciphertext mutation from I/Q impairment, and label non-NR models accurately. |
| R6 | Use fresh PDCP security state for new PDUs, and preserve correct state across retransmissions. |
| R7 | Track each original packet through segmentation, retries, drops, and application disposition without double-counting. |
| R8 | Fail explicitly on unsupported protections/profiles, missing required checks, or invalid configuration. |
| R9 | Publish sanitized, authenticated lab telemetry; never enforce production policy from these tests. |

### 2.1 Three fidelity tiers, two injection modes

| Tier | Implementation | Permitted claim |
| --- | --- | --- |
| `packet_model` | UDP/checksum and abstract XOR tests; no NR waveform. | Validates mask arithmetic, checksums, offsets, shuffling, and scoring only. |
| `nr_loopback` | Matched software UE/gNB stack and simulated baseband channel. | Tests transport of modified PDCP data through the configured NR PHY. |
| `oai_integration` | Version-pinned OAI UE/gNB in an isolated RF-simulation setup, with instrumented PDCP hooks. | Tests integration behavior of that specific OAI build/configuration. |

`controlled_mutation` changes protected PDCP data **before** lower-layer encoding.
The adapter regenerates RLC/MAC framing and PHY CRC/FEC over that modified PDU.
Successful CRC verification is expected and does not establish authenticity.
This emulates the paper's assumed ciphertext-modification capability; it does
not simulate an RF adversary learning how to intercept a scheduled transmission.

`waveform_impairment` changes received I/Q samples, not selected packet bits.
The receiver may correct errors, reject a transport block, retransmit, lose
delivery, or deliver corrupted data. One changed sample is not one predictable
plaintext bit flip. Coding, scrambling, modulation, mapping, and synchronization
intervene.

Do not combine the two modes in the first implementation. A combined experiment
requires a separately named scenario with attribution to both injections.

## 3. Packet and attack mechanics

### 3.1 Baseline packet contract

Use uplink, one UE and one data radio bearer, IPv4 without options/fragmentation,
UDP with a nonzero valid checksum, no header compression, and a 12-byte payload
of three IEEE-754 float32 values in **network byte order**. Other formats require
new layout profiles. These restrictions are choices for this design, not paper
requirements or general properties of 5G.

| Field | Byte offset from start of PDCP SDU | Length |
| --- | --- | --- |
| IPv4 header | 0 | 20 |
| UDP header | 20 | 8 |
| UDP checksum | 26 | 2 |
| Position float | 28 | 4 |
| Velocity float | 32 | 4 |
| Acceleration float | 36 | 4 |

IPv4 total length is 40; UDP length is 20. The checksum covers the UDP header
and payload plus a 12-byte IPv4 pseudoheader containing addresses, zero,
protocol `17`, and UDP length. The IPv4 header checksum does not cover payload.
The pseudoheader is used in calculation but is not serialized in the UDP packet.

PDCP header length is an adapter output, not a constant: for example, a selected
18-bit data-PDU sequence-number profile has a three-byte header. With contiguous
SDU ciphering and no compression, `pdu_bit = 8 * header_bytes + sdu_bit`.
If integrity is enabled, exclude MAC-I from this guide's mutation/permutation
region even if the selected implementation also ciphers it. Validate exact
coverage and processing order against the pinned stack.

### 3.2 Bit numbering and aligned pair selection

All indices are zero-based, **MSB first within a byte**:

```text
byte 0: positions 0..7 correspond to masks 0x80..0x01
byte 1: positions 8..15 correspond to masks 0x80..0x01
UDP column = (sdu_bit - 8 * udp_offset) modulo 16
```

Two positions are aligned if they refer to different checksum-covered words
and have the same UDP column. Their raw ciphertext bit values do not reveal
the corresponding plaintext relationship.

For an XOR cipher, `C = P XOR K` and
`(C XOR delta) XOR K = P XOR delta`. This is malleability without decryption,
not a way to learn arbitrary plaintext or break the cipher key.

The Internet checksum folds carries into a 16-bit one's-complement sum and
stores its complement. Verification of an enabled checksum gives `0xffff`.
Flipping a bit of weight `w` changes a covered word by `+w` or `-w`:

| Paired fields | Cancellation condition using ordinary transmitted checksum bytes |
| --- | --- |
| Two payload words | Original bits differ, so the changes have opposite signs. |
| Payload and stored checksum | Original transmitted bits differ, so their contributions to the verification sum cancel. |

The paper's Figure 4(a) uses the opposite checksum parity convention; Section
V-A notes an inverted checksum representation in OAI. Do not copy that figure
as the implementation oracle: verify serialized bytes using known checksum
vectors. Boundary cases, including IPv4's disabled-checksum value `0x0000`,
must have an explicit disposition.

### 3.3 Attack families and field meaning

| Plan | Deterministic selection rule, independent of original values |
| --- | --- |
| `none` | Empty mask; not counted as an injected attack. |
| `random_bits` | Seeded sampling without replacement from the allowed region. |
| `checksum_payload` | Choose a payload field bit and its checksum-column partner. For 4/6/8 flips use 2/3/4 distinct pairs without reusing positions or checksum columns. |
| `payload_payload` | Choose bits in two distinct payload words with equal checksum columns. Never modify checksum bytes. |

A float32 has sign bit 0, exponent bits 1-8, and fraction bits 9-31 in this
network-order profile. Thus sign mask is `0x80000000`, second exponent MSB is
`0x20000000`, and fraction MSB is `0x00400000`. The paper's Table III attacks
these categories in velocity/acceleration. Changing an exponent may produce a
large value or a non-finite value; changing a sign does not guarantee checksum
acceptance. Validate finite values and schema before classifying acceptance.

Keep a public, predefined candidate layout for an aligned attack. It is a
**threat-model assumption**, not an assertion that encrypted IP fields are
observable on real radio traffic. For shuffling comparisons, use the same
nominal attack positions on the transmitted shuffled region; never reveal the
secret permutation to "correct" the attack.

## 4. Software decomposition and interfaces

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart TB
    subgraph Setup["1. Set up the experiment"]
        direction LR
        C["Scenario config"] --> R["Experiment runner"] --> G["Synthetic traffic<br/>+ layout"]
    end
    subgraph Protect["2. Protect and alter"]
        direction LR
        P["PDCP protection"] --> S["Optional lab shuffle"] --> A["Ciphertext mutation"]
    end
    subgraph Radio["3. Transmit"]
        direction LR
        T["RLC / MAC /<br/>NR PHY encoder"] --> W["Channel + optional<br/>I/Q impairment"] --> D["NR PHY / MAC /<br/>RLC receiver"]
    end
    subgraph Receive["4. Receive and judge"]
        direction LR
        U["Unshuffle +<br/>PDCP receive"] --> V["UDP + application<br/>validation"] --> O["Isolated oracle +<br/>outcome ledger"]
    end
    subgraph Report["5. Report"]
        direction LR
        E["Sanitized event<br/>exporter"] --> H["Security Hub /<br/>lab audit"]
    end
    Setup --> Protect --> Radio --> Receive --> Report
```

The mutation component sees immutable protected bytes and allowed positions
only. Security state belongs to the trusted adapter. The oracle receives the
original fixture through a separate runner channel, never through the attack
component.

For an integrated 5G deployment, the uplink path is
`UE -> gNB (PDCP deciphering) -> N3 -> UPF -> data-network application`.
AMF/SMF establish access/session state; they do not apply this PDCP mutation.
The paper's sender-side injection is in the UE path. A minimal NR loopback can
terminate at a lab application sink after gNB PDCP rather than instantiate a
5GC; declare `core_path=omitted` in that report and do not claim UPF or full-core
validation. The OAI integration manifest must declare its core and application
endpoints if it exercises the complete path.

| Component | Owns | Input / output contract |
| --- | --- | --- |
| Config validator | Versioned scenarios and capability checks | Parsed config -> validated scenario or structured error. |
| Traffic generator | Packet bytes, layout, original value fixture | Traffic seed -> immutable SDU and private expected payload. |
| Attack planner | Public format assumptions and schedule | Candidate positions + attack seed -> unique nominal positions. |
| Stack adapter | PDCP contexts, RLC/MAC/PHY, transport provenance | SDU -> protected PDU -> I/Q -> received payload and evidence. |
| Channel model | AWGN/fading and impairment schedules | Complex samples + channel seed -> samples with channel metadata. |
| Outcome ledger | Packet identity, deadlines, layer outcomes | Trace events + delivered bytes -> one final disposition per packet. |
| Reporter/exporter | Statistics and minimized lab events | Final ledger -> local report and Hub-compatible event. |

### 4.1 Adapter contract

The following types specify behavior; they are **not existing Python/OAI APIs**.
Implement them as bindings or an IPC bridge to the chosen stack. Do not invent
replacement NR coding or encryption inside the runner.

```python
from dataclasses import dataclass
from typing import Protocol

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

class StackAdapter(Protocol):
    def validate_capabilities(self, scenario) -> None: ...
    def reset_session(self, private_context) -> None: ...
    def protect(self, sdu: bytes, packet_id: int) -> ProtectedPdu: ...
    def transmit_and_receive(
        self, pdu: ProtectedPdu, channel, impairment, deadline_s: float
    ) -> ReceiveResult: ...
    def close(self) -> None: ...
```

`protect` returns a PDU after native transmit integrity/ciphering and any lab
shuffle. `sdu_offset_bytes` describes the explicitly supported contiguous region;
validate its bounds and exclude headers/tags. Noncontiguous coverage needs a
new adapter contract, not guessed offsets.

`transmit_and_receive` encodes the supplied **already protected** bytes; it must
not invoke PDCP protection again. It owns RLC/MAC segmentation and NR encoding,
channel/impairment application, receiver reassembly, unshuffling, native PDCP
validation, UDP checks, and application validation. It waits until delivery or
the configured deadline while recording all attempts. A deadline is an observed
delivery timeout; do not turn a single failed transport block into a final
packet drop while retry budget remains.

No-attack control packets take the identical adapter path. `close` releases
workers and lab buffers even after failure. Exceptions abort the scenario with
a visible error record; they are not counted as channel drops.

### 4.2 PDCP and retransmission state

Keep sender and receiver synchronized on cipher/integrity algorithms, key
references, direction, bearer, sequence number and hyper-frame state used for
COUNT. COUNT must not repeat for distinct newly protected PDUs under the same
key/bearer/direction tuple. Never derive lab security keys from published
traffic or channel seeds.

For RLC/HARQ retries, retain the same attacked PDCP PDU and original PDCP COUNT;
let the stack vary lower-layer transmission processing correctly. Do not run
the XOR mask again on a retry, which could undo the attack. Record one
`packet_id` plus distinct lower-layer attempt IDs. For waveform mode, define
whether a burst affects the first attempt or every attempt; the default is first.

Replay/duplicate rejection, out-of-order delivery, COUNT reconstruction,
and expiry remain native receiver responsibilities. Lab shuffling reversal
must use receiver-reconstructed COUNT before normal PDCP payload processing.
Do not ship COUNT or keystream from the attack component to the receiver.

### 4.3 NR and OAI wiring

The software channel must include the chosen transport-block CRC, coding
(LDPC for NR shared-channel data), rate matching, scrambling, modulation,
resource mapping, OFDM, and corresponding receive processing. Record
synchronization/channel-estimation settings and reference-signal handling.
A raw PDCP PDU is not a transport block: RLC segmentation and MAC multiplexing
must remain present.

Begin with FR1 uplink, one layer/SISO, normal cyclic prefix, 30 kHz subcarrier
spacing, QPSK, and a validated low-rate MCS profile. The adapter's committed
radio fixture must specify bandwidth/BWP, numerology, MCS table/index,
resource allocation, FFT/sample rate, DMRS, transport-block sizing, decoder
iterations, and retry policy. Record the scheduler's actual allocation per
attempt; never assume packet length directly sets transport-block length.

The paper reports these OAI insertion points (Section V-A, p. 4):

| Reported location | Integration task |
| --- | --- |
| `openair2/LAYER2/nr_pdcp/nr_pdcp_oai_api.c`, `deliver_pdu_drb_ue` | Inspect whether the pinned build hands already protected PDCP data to lower layers here; insert mutation after protection, not merely by function name. |
| `openair2/LAYER2/nr_pdcp/nr_pdcp_entity.c`, `nr_pdcp_entity_process_sdu` | Wire sender-side experimental shuffle after ciphering. |
| Same file, `nr_pdcp_entity_recv_pdu` | Wire inverse shuffle before native deciphering/validation, using reconstructed security state. |

These are **paper-reported names**, not verified symbols for a current OAI
release. The PDF points to `DerekDuan615/5G-Bit-Flipping-Attack-Exploration`,
branch `keystream-based-shuffle`; its code has not been reviewed for this guide.
Pin the selected OAI commit and inspect actual buffer ownership, tag coverage,
threading, and call order before patching.

Copy mutation buffers or use stack-approved ownership; never mutate a buffer
concurrently consumed by PHY or retained for an unattacked reference run.
Place hooks behind a lab-only build/config flag, default off. Hooks must not
log keys, keystreams, or decrypted payloads. Add trace IDs outside packet bytes
and propagate them through segmentation in adapter metadata.

## 5. Executable packet-model examples

These standard-library examples implement real checksum/bit operations.
They do **not** implement NEA, NIA, PDCP, or an NR waveform. Run the blocks in
this section together in order in Python 3.10+.

### 5.1 Serialize the packet and verify the UDP checksum

```python
import ipaddress
import math
import struct

def folded_sum(data: bytes) -> int:
    if len(data) % 2:
        data += b"\x00"
    total = sum(int.from_bytes(data[i:i + 2], "big")
                for i in range(0, len(data), 2))
    while total >> 16:
        total = (total & 0xffff) + (total >> 16)
    return total

def checksum(data: bytes) -> int:
    return (~folded_sum(data)) & 0xffff

def pseudoheader(src: bytes, dst: bytes, udp_length: int) -> bytes:
    return src + dst + struct.pack("!BBH", 0, 17, udp_length)

def build_packet(src_port: int = 9850) -> bytes:
    src = ipaddress.IPv4Address("192.0.2.1").packed
    dst = ipaddress.IPv4Address("198.51.100.2").packed
    payload = struct.pack("!fff", 300.0, 25.0, 2.0)
    udp_length = 8 + len(payload)
    udp = struct.pack("!HHHH", src_port, 10001, udp_length, 0) + payload
    tag = checksum(pseudoheader(src, dst, udp_length) + udp) or 0xffff
    udp = udp[:6] + struct.pack("!H", tag) + udp[8:]
    ip = struct.pack("!BBHHHBBH4s4s",
                     0x45, 0, 20 + udp_length, 1, 0, 64, 17, 0, src, dst)
    ip = ip[:10] + struct.pack("!H", checksum(ip)) + ip[12:]
    return ip + udp

def valid_udp(packet: bytes) -> bool:
    if len(packet) != 40 or packet[0] != 0x45 or packet[9] != 17:
        raise ValueError("Unsupported baseline packet layout")
    if int.from_bytes(packet[2:4], "big") != len(packet):
        raise ValueError("IPv4 length mismatch")
    if int.from_bytes(packet[6:8], "big") & 0x3fff:
        raise ValueError("Fragmented packet unsupported")
    if folded_sum(packet[:20]) != 0xffff:
        return False
    udp = packet[20:]
    if int.from_bytes(udp[4:6], "big") != len(udp):
        raise ValueError("UDP length mismatch")
    if udp[6:8] == b"\x00\x00":
        raise ValueError("Disabled UDP checksum invalid for this experiment")
    return folded_sum(pseudoheader(packet[12:16], packet[16:20],
                                  len(udp)) + udp) == 0xffff

def values(packet: bytes) -> tuple[float, float, float]:
    if len(packet) != 40:
        raise ValueError("Expected baseline packet length")
    result = struct.unpack("!fff", packet[28:])
    if not all(math.isfinite(v) for v in result):
        raise ValueError("Non-finite application value")
    return result
```

`valid_udp` returns false for failed checks and raises for unsupported fixtures.
The production adapter must record the corresponding explicit rejection/error.
Do not use this narrow parser for arbitrary IP traffic.
Validate generated fixtures before injection. On the receive path, damaged
headers, lengths, or an attack-created disabled checksum are expected
`transport_reject` outcomes, not infrastructure crashes. Use explicit parser
error types in the adapter to distinguish those malformed received records
from unsupported input configuration. Shuffling can move a mutation into an
IP header, so these rejection cases belong in the attack test matrix.

### 5.2 Select aligned positions and mutate bytes

```python
def flip_bits(data: bytes, positions: list[int]) -> bytes:
    if len(set(positions)) != len(positions):
        raise ValueError("Duplicate flip positions")
    if any(p < 0 or p >= 8 * len(data) for p in positions):
        raise ValueError("Flip position outside buffer")
    result = bytearray(data)
    for p in positions:
        result[p // 8] ^= 1 << (7 - p % 8)
    return bytes(result)

def checksum_partner(payload_bit: int, udp_offset: int = 20,
                     checksum_offset: int = 26) -> int:
    if payload_bit < 8 * (udp_offset + 8):
        raise ValueError("Not a UDP payload bit")
    column = (payload_bit - 8 * udp_offset) % 16
    return 8 * checksum_offset + column

acceleration_bit = 8 * 37  # Float32 exponent LSB, mask 0x00800000.
pair = [checksum_partner(acceleration_bit), acceleration_bit]
assert pair == [216, 296]  # SDU positions, not whole-PDU positions.

original = build_packet()
assert valid_udp(original)
altered = flip_bits(original, pair)
assert valid_udp(altered)
assert values(original) == (300.0, 25.0, 2.0)
assert values(altered) == (300.0, 25.0, 4.0)

other_fixture = build_packet(src_port=10000)
assert valid_udp(other_fixture)
assert not valid_udp(flip_bits(other_fixture, pair))
```

### 5.3 Follow the worked example from packet to ciphertext to receiver

| Step | Fixture with source port 9850 |
| --- | --- |
| Original acceleration | `0x40000000` = `2.0`. |
| Selected mask | SDU bits 216 and 296: checksum low-byte MSB and acceleration byte 37 MSB. |
| Original / changed UDP checksum | `0x00a5` / `0x0025`; contribution decreases by 128. |
| Changed acceleration | `0x40800000` = `4.0`; covered-word contribution increases by 128. |
| UDP verification | Changes cancel; folded verification sum remains `0xffff`. |
| Three-byte PDCP header example | Whole-PDU positions are 240 and 320. Use adapter offsets in real code. |
| Ciphered PDU modification | The same two masks propagate to plaintext on deciphering without knowing `K`. |
| Ciphering-only receiver | UDP and finite-value schema pass; oracle labels accepted mutation. |
| NIA-protected receiver | Original MAC-I no longer authenticates modified data; deterministic tamper test must reject before application use. |

For source port 10000, original checksum is `0x000f`, changed checksum `0x008f`,
and the verification sum becomes `0x0100`: **the same mask fails**. The two
fixtures explain why a known layout does not guarantee successful mutation.
They are fixed tests, not an oracle-guided attack that chooses masks based on
secret plaintext.

Payload/payload example: select float32 fraction bit 9 in position and velocity
(`8 * 28 + 9`, `8 * 32 + 9`). The original bit values differ for this fixture.
The mask changes `(300.0, 25.0)` to `(428.0, 17.0)` and the UDP checksum remains
valid. This is a separate fixture from the paper's `(268.0, 27.0)` example.

### 5.4 Demonstrate the ciphertext mapping without implementing NEA

This fixed byte stream is an **arithmetic fixture, not secure encryption**.
Only the trusted test computes it; the mutation helper receives ciphertext
and positions. Real trials must replace this model with native PDCP protection.

```python
def xor_equal(left: bytes, right: bytes) -> bytes:
    if len(left) != len(right):
        raise ValueError("XOR requires equal-length buffers")
    return bytes(a ^ b for a, b in zip(left, right))

plain = build_packet()
arithmetic_stream = bytes(range(len(plain)))
ciphertext = xor_equal(plain, arithmetic_stream)
header_fixture = b"\x80\x00\x01"  # Offset fixture, not a PDCP parser.
wire = header_fixture + ciphertext
start = len(header_fixture)
mutated_wire = wire[:start] + flip_bits(wire[start:], pair)
assert mutated_wire[:start] == header_fixture
recovered = xor_equal(mutated_wire[start:], arithmetic_stream)
assert recovered == flip_bits(plain, pair)
assert valid_udp(recovered)
assert values(recovered) == (300.0, 25.0, 4.0)
```

## 6. Experimental shuffling and cryptographic controls

### 6.1 Exact transform and permutation scope

The paper's Algorithm 1 derives `K` from the cipher key and per-message control
parameters, obtains a permutation `T` from `PRP(K)`, and transmits
`Cs[T[i]] = C[i]`. The receiver reconstructs `T`, recovers `C[i] = Cs[T[i]]`,
then deciphers. Shuffling is deterministic for matched inputs; its **success
against attacks** is probabilistic. It does not supply authentication.

For this guide's initial lab profile, shuffle **every bit of the ciphered IP
SDU**, length 40 bytes, leaving PDCP header and MAC-I outside the transform.
This defines unambiguous scope but may differ from the paper's OAI patch.
Call this profile `lab_full_sdu_v1`. An exact-paper reproduction must separately
record the patch commit, bit ordering, permutation generator, seed derivation,
and selected region; Algorithm 1 alone does not specify them sufficiently.

Both endpoints configure the same lab profile before the run; there is no new
production wire negotiation. Preserve the original PDCP PDU length. The receiver
unshuffles after COUNT reconstruction and before native deciphering/integrity
processing. Use a bit-level permutation: byte-level shuffling preserves more
column structure and is not equivalent.

```python
def permute_bits(data: bytes, table: list[int],
                 inverse: bool = False) -> bytes:
    size = 8 * len(data)
    if len(table) != size or sorted(table) != list(range(size)):
        raise ValueError("Expected a bijection over all region bits")
    result = bytearray(len(data))
    for i, destination in enumerate(table):
        source, target = (destination, i) if inverse else (i, destination)
        bit = (data[source // 8] >> (7 - source % 8)) & 1
        result[target // 8] |= bit << (7 - target % 8)
    return bytes(result)

sample = b"\x3a\x57"
table = list(reversed(range(16)))  # Arithmetic test, NOT a secret PRP.
assert permute_bits(permute_bits(sample, table), table, inverse=True) == sample
```

The production lab transform generates a Fisher-Yates permutation using
uniform integer draws: for `i = n-1 .. 1`, swap entries `i` and `j` where
`j` is uniformly sampled in `[0, i]`. Use a reviewed keyed generator with
rejection sampling, not modulo-biased draws or Python `random.Random` as a
cryptographic PRP.

For a new variant, domain-separate the shuffle key from cipher/integrity keys
and derive per-PDU randomness using length/profile/bearer/direction/COUNT.
Label it `lab_kdf_variant_v1`, **not** an exact implementation of `PRP(K)`.
Never expose a table/seed derived from keystream in attacker inputs or logs.
Shuffling requires O(n) work and table storage; benchmark allocation and CPU
cost separately from its zero added payload-byte overhead.

### 6.2 Protection modes

| Mode | Transmit / receive rule | Expected security property |
| --- | --- | --- |
| `cipher_only` | Native non-null NEA; no user-plane MAC-I. | Confidentiality, not modification detection. |
| `cipher_nia` | Native non-null NEA and NIA with matching receiver enforcement. | Cryptographic user-plane tamper detection over the configured PDCP coverage. |
| `cipher_shuffle` | Native NEA plus matched lab shuffle, no NIA. | Experimental reduction in field targeting; residual accepted corruption remains. |
| `cipher_app_auth` | Independently authenticated application record inside ciphered UDP. | End-to-end data authenticity beyond the UE/gNB PDCP boundary. |

Verify negotiated algorithm identifiers and actual receiver behavior; reject
a scenario that requests integrity but runs null NIA or lacks integrity checks.
Shuffling must not replace NIA in production. A 32-bit MAC-I has finite forgery
probability; passing deterministic rejection tests is not a proof of no forgery.
Measure the 4-byte MAC-I overhead and CPU/latency on the chosen stack rather
than assuming a general latency penalty.

For an application-authentication fixture, use a separate payload profile:
`sequence_u64_be || three_float32_be || tag_16_bytes` (36 bytes). A lab HMAC
SHA-256 truncated to 16 bytes covers a fixed domain label, sequence, and values
with an independent key. The receiver verifies with constant-time comparison
and rejects replayed sequences before parsing values. This is **not NIA**.
Its offsets and UDP/IP lengths differ from the 12-byte baseline and must be
generated by a new layout; never reuse the baseline parser or masks.

## 7. Waveform impairment example and channel conventions

This self-contained sample impairment requires NumPy. It accepts complex I/Q
only and adds seeded complex noise to a bounded window. It does not target a
particular NR resource or decoded bit.

```python
import math
import numpy as np

def sample_burst(iq, start: int, length: int,
                 relative_power_db: float, seed: int):
    samples = np.asarray(iq)
    if samples.ndim != 1 or not np.iscomplexobj(samples):
        raise ValueError("Expected one-dimensional complex I/Q")
    if not np.all(np.isfinite(samples)):
        raise ValueError("Non-finite I/Q samples")
    if start < 0 or length <= 0 or start + length > samples.size:
        raise ValueError("Burst window outside waveform")
    if not math.isfinite(relative_power_db):
        raise ValueError("Non-finite burst power")
    reference_power = float(np.mean(np.abs(samples) ** 2))
    if not math.isfinite(reference_power) or reference_power <= 0:
        raise ValueError("Invalid waveform reference power")
    burst_power = reference_power * 10.0 ** (relative_power_db / 10.0)
    if not math.isfinite(burst_power) or burst_power <= 0:
        raise ValueError("Invalid requested burst power")
    rng = np.random.default_rng(seed)
    noise = np.sqrt(burst_power / 2.0) * (
        rng.standard_normal(length) + 1j * rng.standard_normal(length))
    result = samples.astype(np.complex128, copy=True)
    result[start:start + length] += noise
    return result

waveform_fixture = np.ones(2048, dtype=np.complex128)
impaired = sample_burst(waveform_fixture, 1000, 128, -10.0, 23)
assert np.array_equal(impaired[:1000], waveform_fixture[:1000])
assert np.array_equal(impaired[1128:], waveform_fixture[1128:])
assert np.array_equal(impaired,
                      sample_burst(waveform_fixture, 1000, 128, -10.0, 23))
```

Apply channel propagation first, then this burst to the receiver waveform.
Power is relative to mean channel-output sample power over the entire supplied
waveform, including any cyclic prefix/idle samples; record that convention.
A requested `-10 dB` is expected noise power, not exact power in one finite
random realization. Zero reference power is an error, not a silent no-op.

For AWGN-only runs, define `SNR = 10 log10(Psignal/Pnoise)` using the same
complex-sample convention, with variance `Pnoise/2` in each real component.
Do not call that value `Eb/N0` without accounting for coding, modulation, and
resource overhead. Record the NumPy/generator version and stream derivation.
Multipath, timing offset, CFO, and receiver-estimation effects are later
scenarios, not hidden changes to the baseline.

An NR-level trial calls the adapter with the same protected, unmodified PDU and
the configured impairment callback. The receiver owns synchronization,
equalization, LLR production, decoding, and CRC/HARQ decisions. The sample
fixture above tests impairment arithmetic only; it is not an NR waveform.

## 8. Scenario configuration and experiment runner

The following YAML is a proposed schema/example, **not a runnable command or
an existing repository tool**. Unknown fields and unsupported combinations
are configuration errors.

```yaml
schema_version: 1
scenario_id: ul-checksum-pair-cipher-only-v1
tier: nr_loopback
mode: controlled_mutation
traffic:
  profile: ipv4_udp_float3_be_v1
  packets_per_run: 5000
  interval_ms: 10
  distribution: varied_finite_float32
  seed: 101
attack:
  family: checksum_payload
  total_flipped_bits: 2
  target: acceleration_exponent_lsb
  seed: 102
protection:
  mode: cipher_only
  private_context_ref: lab-context-01
radio:
  fixture: nr-ul-qpsk-low-rate-v1
  stack_commit: REQUIRED_PINNED_COMMIT
  harq: disabled
  rlc_mode: UM
channel:
  model: noiseless
  seed: 103
receiver:
  delivery_deadline_ms: 100
  schema_policy: finite_float3
output:
  lab_only: true
  retain_raw_iq: false
```

The radio fixture and committed stack build are prerequisites to `nr_loopback`;
the placeholder must fail validation. Use disabled HARQ/RLC UM for the
isolation profile; then define a separate retry-enabled profile with explicit
budgets. UM does not acknowledge/retransmit lost RLC data; do not infer reliability
from PHY success alone.

Validate even total flip counts for paired attacks, available distinct
positions/columns, nonzero checksums, known protection profiles, positive
deadlines, finite channel parameters, and full required instrumentation.
Waveform scenarios require a burst window/power/attempt policy and an I/Q-capable
adapter; packet-model scenarios must reject waveform-only requests.

### 8.1 Execution lifecycle

```text
CREATED -> VALIDATED -> BASELINE_CHECKED -> RUNNING -> DRAINING -> COMPLETED
                   any implementation/configuration error -> FAILED
```

Baseline failures block the affected profile. After the last transmitted packet,
drain outstanding retry/reassembly work until its deadlines; then finalize
timeouts. A stopped run is `CANCELLED` with completed/incomplete counts, not a
successful report.

```python
# Orchestration pseudocode; helper objects are proposed contracts.
def run_scenario(config, adapter, traffic, planner, channel, ledger, exporter):
    validate_config(config)
    adapter.validate_capabilities(config)
    try:
        adapter.reset_session(load_private_context(config.protection))
        verify_no_attack_baseline(adapter, config)
        for packet_id, fixture in enumerate(traffic.generate(config)):
            pdu = adapter.protect(fixture.sdu, packet_id)
            positions = planner.select(fixture.public_candidates)
            begin = pdu.sdu_offset_bytes
            end = begin + pdu.sdu_length_bytes
            if begin < 0 or end > len(pdu.wire):
                raise ValueError("Adapter supplied invalid mutation region")
            region = pdu.wire[begin:end]
            mutated = flip_bits(region, positions)
            wire = pdu.wire[:begin] + mutated + pdu.wire[end:]
            attacked = ProtectedPdu(wire, begin, end - begin,
                                    packet_id, pdu.context_ref)
            ledger.begin(packet_id, fixture.private_expected, positions)
            received = adapter.transmit_and_receive(
                attacked, channel, None, config.deadline_s)
            ledger.finalize(packet_id, received)
        report = ledger.complete()
        exporter.publish_sanitized(report)
        return report
    finally:
        adapter.close()
```

This isolation runner executes one packet at a time; `transmit_and_receive`
enforces configured inter-packet pacing. If delivery takes longer than the
requested interval, the next send is delayed: this runner does not claim a
fixed offered load. Record actual send times. Positions are relative to the mutation
region, obtained from the agreed layout. For the baseline contiguous profile
they equal SDU positions; never pass whole-PDU offsets to `flip_bits(region)`.
The waveform runner passes the original PDU and an impairment callback instead
of this mutation path. No-attack plans use an empty mask.

For concurrent throughput experiments, schedule sends asynchronously while
keeping one serial owner per PDCP context and a thread-safe outcome ledger.
Do not parallelize mutation of a shared PDU or reset active contexts. Such
experiments need a separately documented scheduler and load profile.

Define `varied_finite_float32` as independent uniform draws for position in
`[-1000, 1000)`, velocity in `[-100, 100)`, and acceleration in `[-20, 20)`,
rounded by `struct.pack("!fff", ...)`. Pin the traffic generator/version.
These ranges/units are synthetic test choices, not physical vehicle guarantees.
The finite-only acceptance schema intentionally allows large-but-finite field
changes; any application range/rate-of-change policy is a separate profile.

Public traffic seeds generate varied finite values and/or fixed fixtures;
they must not become a plaintext channel to a realistic attacker. Isolate
traffic generation and attack processes, and treat reproducible traffic
knowledge as evaluator-only. Derive separate labeled random streams for
traffic, attack, channel, and each attempt. Keep channel realization labels
paired across protection comparisons, but use independent valid security
contexts; do not reuse a keystream across different protected records.

## 9. Outcome model, metrics, and reporting

### 9.1 Packet disposition and evidence

Use `packet_id` as out-of-band provenance so a corrupted in-band identifier
cannot change attribution. Map it through RLC segments and transport blocks;
one transport block may contain multiple packets and one packet may span blocks.
Do not assume a one-to-one mapping.

| Final disposition | Required observation |
| --- | --- |
| `accepted_unchanged` | Application validations pass and payload bytes equal the original fixture. |
| `accepted_modified` | Application validations pass and payload bytes differ from the fixture. |
| `pdcp_integrity_reject` | Native receiver explicitly records failed MAC-I. |
| `pdcp_state_reject` | Native duplicate/replay/state rejection, not a failed MAC-I. |
| `transport_reject` | Valid instrumentation records IP/UDP failure or invalid transport delivery. |
| `application_auth_reject` | Application authenticator or replay policy rejects the record. |
| `application_schema_reject` | Authenticated/transport-valid data violates declared schema, including NaN/infinity. |
| `delivery_timeout` | No final delivery by deadline after retries/reassembly; retain causal layer evidence. |
| `unresolved` | Required evidence cannot attribute outcome; report explicitly and invalidate required acceptance gates. |

Store PHY decode/CRC failures and retry attempts as evidence even when the packet
eventually arrives. For timeouts, identify last observed stage (PHY/RLC/etc.)
only when instrumented; do not assert that every timeout was an attack success.
Infrastructure exceptions set run failure rather than inflating timeout counts.

### 9.2 Minimum local record

```json
{
  "schema_version": 1,
  "run_id": "lab-run-001",
  "scenario_id": "ul-checksum-pair-cipher-only-v1",
  "packet_id": 17,
  "injection_applied": true,
  "requested_flips": 2,
  "actual_flips": 2,
  "mode": "controlled_mutation",
  "protection": "cipher_only",
  "final_disposition": "accepted_modified",
  "target_field_changed": true,
  "latency_ms": 8.2,
  "attempt_count": 1,
  "evidence_ref": "local-trace-001:17"
}
```

The ledger additionally stores validated config/build hashes, seed labels,
timestamps, mutation positions, protection enforcement, and per-attempt radio
evidence. Original/received synthetic bytes, when needed for debugging, stay
in restricted local artifacts; never export security keys or keystream.
`actual_flips` is the Hamming distance at the injection hook, not an assumption
about decoded bits. Waveform mode uses sample-window/power metadata instead
and does not fabricate a requested plaintext flip count.

### 9.3 Metrics with explicit denominators

| Metric | Definition |
| --- | --- |
| Accepted-mutation rate | `accepted_modified / actually_injected_packets`. |
| Conditional mutation rate | `accepted_modified / application_accepted_injected_packets`. Undefined when denominator is zero. |
| Delivery rate | Application-accepted packets / submitted packets; report attacked and no-attack groups separately. |
| Targeted mutation rate | Application-accepted injected packets with the nominated field changed / actually injected packets. |
| First-attempt BLER | Failed first decoded transport blocks / first attempted transport blocks, with observation coverage. |
| BER | Errors / compared bits at a named matching pre/post-FEC boundary; omit if correspondence is unavailable. |
| Reject/timeout rates | Each final disposition / submitted packets, with group and unresolved counts. |
| Latency | Generation-to-application delivery p50/p95/p99 for accepted packets; report censored timeout counts separately. |
| Overhead | Added PDCP/application bytes, CPU time, allocations, and memory per protection mode. |

For no-attack controls, injected-packet mutation rates are undefined, not zero.
Missing checks are unknown, never passing defaults. Count a packet once despite
retransmissions; count transport-block attempts separately for BLER.

Use at least 5,000 packets per main scenario and multiple independent runs.
Report 95% Wilson intervals for independent packet proportions; near 3%, 5,000
samples yield roughly a 0.5-percentage-point half-width. For correlated channel
or trajectory samples, report run-level/block-resampled uncertainty instead.
With zero successes in `N` independent trials, the approximate one-sided 95%
upper bound is `3/N`, not zero.

For a paper reproduction track, use the same documented NGSIM trajectory
selection/window and 500 samples if recoverable. Record preprocessing, units,
float serialization, missing-data handling, and checksums. The PDF does not
fully specify the trajectory identifiers and wire format, so do not claim an
exact reproduction without additional artifacts. Synthetic varied floats are
a validation dataset, not a substitute for the paper's results.

## 10. Security Hub integration and operational safeguards

The Hub remains in the [separate security plane](design-notes.md), outside
UE/gNB/UPF user traffic. An operator-defined, authenticated lab adapter exports
aggregate experiment evidence, not packet data or subscriber keys.

The proposed `lab.ota_simulation.completed.v1` event contains `event_id`,
`run_id`, `scenario_id`, `environment=simulation`, source workload identity,
completion time, protection profile, build/config hashes, counts/denominators,
uncertainty, instrumentation coverage, and a restricted report reference.
Do not describe this as a standardized 3GPP event or existing Hub API.

Require mutually authenticated transport, lab-only authorization, schema
validation, retention policy, and deduplication on `event_id`. Persist a local
report before export; retry boundedly on export failure and record a visible
`export_failed` status. A completed simulation with failed export is not
reported as end-to-end published success.

Never export raw payload, I/Q, permutation tables, secrets, or SUPI/SUCI values.
Research rates must not automatically quarantine a device, change subscriber
admission, or disable protection. Correlate environmental decode errors
separately from confirmed integrity failures; neither alone proves an attacker
identity.

Bound packet counts, sample buffers, retry budgets, wall-clock duration, and
artifact storage. Disable hooks outside the authorized lab build. Private
security contexts may be retained only in encrypted, restricted replay
artifacts; public seeds alone cannot reproduce secret crypto state. Pin the
stack, radio fixture, dependency versions, and private context reference for
authorized replay without putting key material in reports.

## 11. Verification plan and acceptance gates

| Test / requirement | Expected result |
| --- | --- |
| Noiseless no-attack round trip (R1, R5) | Exact SDU/application recovery for each supported mode/tier; failures block attack interpretation. |
| Mask arithmetic and bounds (R2) | Exact Hamming distance; duplicate/negative/out-of-range indices rejected; applying the same mask twice restores bytes. |
| Packet fixture (R2) | Length 40, IPv4 checksum valid, UDP length 20, correct float values, known checksum `0x00a5` for source port 9850. |
| Checksum fixtures (R2) | Paired success/failure vectors in Section 5 pass; single payload flip fails; odd-length checksum folding and zero-to-`0xffff` serialization covered. |
| PDU mapping (R2, R4) | Adapter header/region boundaries verified; SDU/PDU offsets not mixed; headers and tags unchanged. |
| Threat isolation (R3) | Attack input schema/process boundary contains no plaintext, oracle score, crypto state, or permutation. |
| Shuffling (R4, R6) | Arbitrary bit permutations invert exactly; bad tables fail; equal endpoints agree; changed COUNT/profile yields different per-PDU transform in keyed implementation. |
| Integrity rejection (R4) | Native NIA and application-auth modes reject deterministic altered vectors before application use; no tag recalculation after mutation. |
| NR hook placement (R5) | Lower-layer CRC generated over mutated bytes; waveform mode can correct/reject data without falsely claiming targeted mutation. |
| Retry/state handling (R6, R7) | Same attacked PDU retained; distinct new PDUs use unique security inputs; segmentation/reordering/replay and duplicate deliveries correctly tracked. |
| I/Q impairment (R5, R8) | Only configured samples change; repeatable noise with pinned seed/version; malformed/zero-power windows fail explicitly. |
| Ledger/metrics (R7, R8) | Final counts reconcile to submitted packets, attempt counts separate, zero denominators undefined, unresolved evidence surfaced. |
| Hub export (R9) | No secrets or payloads; lab-only identity; retry/deduplication and visible failure; no production enforcement side effects. |

Also inject adapter crashes, receiver timeout, unavailable integrity telemetry,
unsupported radio profiles, corrupted configuration, COUNT wrap, and cancelled
runs. Each must have a defined failure/state outcome. Do not catch all exceptions
and return an empty or "successful" result.

Acceptance does **not** require matching a 50%/3% rate on arbitrary traffic.
It requires correct operation, sound attribution, and measured uncertainty.
Any deterministic tampered-vector acceptance in an authenticated mode fails
the applicable gate and requires investigation.

## 12. Implementation sequence and deliverables

| Phase | Implement | Exit artifact / gate |
| --- | --- | --- |
| 1: Packet model | Packet/layout builder, checksum oracle, masks, permutation arithmetic, ledger. | Passing Section 5/6 fixtures and unit tests; labeled non-NR report. |
| 2: Adapter baseline | Pinned NR software stack, radio fixture, PDCP contexts, end-to-end trace mapping. | Exact noiseless unmodified round trip and reproducible radio manifest. |
| 3: Ciphertext injection | Post-protection copy/mutation hook, native NIA checks, single-packet runner. | Accepted mutation measured with ciphering only; deterministic tamper rejected with NIA. |
| 4: Lab shuffle | Matched scope/PRP profile, receiver reversal, benchmarks. | Round-trip and state tests; measured targeting/corruption trade-offs. |
| 5: Waveform track | Channel/impairment callbacks, decoder/retry instrumentation. | Corrected errors, drops, and delivered corruption distinguished. |
| 6: Hub/reporting | Versioned events, local artifacts, statistics, export safeguards. | Sanitized persisted report and authenticated, deduplicated lab export. |

Keep algorithm tests separate from expensive NR integration tests. A possible
future implementation layout is `simulation/ota/{config,packets,attacks,runner,
outcomes,reporting}.py`, `simulation/ota/adapters/`, and corresponding unit and
integration tests. The packet-model files now exist (Section 13); the NR and OAI
adapters do not, and this document is the contract for creating them.

Before committing to an OAI implementation, resolve and record: the selected
commit and supported RF-simulation channel hooks; native protection coverage
and verified symbol locations; the exact shuffle generator/scope if claiming
paper reproduction; and Hub event ingestion/authorization owned by the operator.
An unsupported capability blocks that fidelity tier rather than falling back
silently to a packet model.

## References and implementation targets

- Reviewed paper: [Bit-Flipping Attack Exploration and Countermeasure in 5G Network](../../references/research/Bit-Flipping_Attack_Exploration_and_Countermeasure.pdf),
  Sections II-VI and Algorithm 1, at the source revision in Section 1.
- Existing project context: [Security Hub implementation design notes](design-notes.md),
  particularly placement, runtime components, and data handling.
- Verify the selected releases of 3GPP TS 33.501 (security), TS 38.323 (PDCP),
  TS 38.322 (RLC), TS 38.321 (MAC), TS 38.212 (coding), TS 38.211 (PHY), and
  TS 38.214 (physical-layer procedures). These are implementation targets,
  not additional documents reviewed for this PDF-derived guide.
- UDP/checksum implementation targets: RFC 768, RFC 1071; IPv4: RFC 791.
  The examples specify their own narrow, testable packet profile.

## 13. Phase-one implementation and validation notes

This section is additive implementation status for this design; it does not
change the earlier requirements or examples.

The repository now includes an isolated `packet_model` implementation under
`src/security_hub/simulation/ota/`. It covers the 40-byte IPv4/UDP/float32
fixture, checksum vectors, aligned and random synthetic mutations, PDCP-header
mapping, HMAC-derived arithmetic protection fixtures, a keyed bit permutation,
NIA-style deterministic tamper rejection, one-final-disposition ledger,
explicit denominators, Wilson intervals, local JSON reports, and sanitized
`lab.ota_simulation.completed.v1` export records. The adapter never opens a
socket, addresses a radio, or implements NEA, NIA, OAI, or NR PHY coding.

`nr_loopback`, `oai_integration`, waveform injection, and
`cipher_app_auth` are intentionally rejected by the packet-model capability
validator rather than silently falling back. Their contracts and acceptance
gates remain the required implementation targets for a separately pinned stack
and radio fixture.

The committed model artifact is
`models/ota-simulation-anomaly-v1.json`. It is a dependency-free robust-z
baseline trained on 320 deterministic synthetic nominal runs and validated on
240 held-out rows (120 nominal and 120 review cases). The recorded held-out
result is recall `1.0` and false-positive rate `0.0`, within the configured
gates of at least `0.95` recall and at most `0.05` false-positive rate. The
artifact records its dataset version, seed, SHA-256 digest, and validation
result; `OtaSimulationAnalysisAgent` refuses to use an unvalidated artifact and
cannot emit executable actions.

The model is specific to aggregate synthetic `packet_model` outcomes. It is
not trained on production traffic, does not identify attackers, does not prove
cryptographic security, and must not drive admission, quarantine, or network
policy. Reproduce the committed artifact with
`python -m security_hub.ml.ota_train models/ota-simulation-anomaly-v1.json`.
Run the isolated example with
`security-hub-run-ota examples/ota_packet_scenario.json --demo-context
--no-pacing`; the demo context is deliberately marked as a non-secret arithmetic
fixture.

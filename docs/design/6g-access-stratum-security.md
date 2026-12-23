<h1 align="center">6G Access-Stratum Security: Detailed Notes and Diagrams</h1>

This document is a detailed, structured rendering of [`references/industry/6G Security.pdf`](../../references/industry/6G%20Security.pdf). It preserves the source's technical points and redraws its six figures as Mermaid diagrams so their relationships and flows remain readable in Markdown. The diagrams are explanatory recreations, not protocol specifications.

## 1. Security landscape and design principles

Access-Stratum (AS) security protects communication between the user equipment (UE) and the radio access network (RAN). In the 5G model, confidentiality and integrity protection are applied at the Packet Data Convergence Protocol (PDCP) layer. That leaves MAC-layer control elements (MAC CEs) without cryptographic protection, even as more time-critical radio functions—mobility, scheduling, synchronization, and power saving—depend on them. Manipulating such signaling can affect availability and radio behavior. A 6G security boundary should therefore extend protection to security-sensitive MAC signaling and account for a new termination point in the Distributed Unit (DU).

The broader environment also changes the requirements: quantum computing motivates long-term cryptographic margin; capable smartphones and new device classes such as extended-reality (XR) devices enlarge the attack surface; and AI-native and immersive services bring different performance, reliability, and security needs. The resulting design needs stronger and more efficient cryptography, authenticated broadcast information, and protection for lower-layer signaling.

### 1.1 Secure by design

Protection should be part of the initial 6G design, based on threat modeling, trust-boundary analysis, and risk-based decisions—not added after deployment. Crypto-agility should be built into the architecture: algorithm identifiers need to be negotiable, and protocol formats need headroom for larger keys and signatures so algorithms can evolve without redesigning the radio interface.

### 1.2 Main enhancement areas

- **Protected lower layers:** Extend protection below PDCP to security-sensitive MAC CEs; a DU-terminated security context is then needed.
- **False-base-station resistance:** Authenticate selected broadcast system information (SI), which a UE receives before it has an AS security context.
- **Flexible user-plane (UP) protection:** Separate UP key lifetimes and keys where appropriate to avoid needless refreshes and contain compromise.
- **Algorithm strength and efficiency:** Use 256-bit algorithm families and authenticated encryption with associated data (AEAD) for combined confidentiality and integrity where required.
- **Secure mobility and freshness:** Maintain fresh security contexts across node changes and mobility.
- **Key separation:** Isolate control-plane (CP), UP, and MAC keys according to their functions and termination points.

### Figure 1 — 6G AS-security overview

The diagram presents the security topics as a connected set of enhancements, under the shared principles of secure-by-design, cryptographic agility, and risk-based protection.

```mermaid
flowchart LR
    core["6G AS security"]
    crypto["Stronger cryptography<br/>256-bit algorithms, AEAD,<br/>authentication-tag strength"]
    mac["MAC CE protection<br/>Integrity and replay protection<br/>Critical radio control signaling"]
    mobility["Secure mobility<br/>Key freshness and context continuity<br/>Protection across node changes"]
    auth["Base-station authenticity<br/>Signed system information<br/>Protection during initial access"]
    separation["Key separation<br/>CP / UP and CU / DU boundaries<br/>Service-specific isolation"]
    principles["Secure by design<br/>Cryptographic agility<br/>Risk-based protection"]
    core --- crypto
    core --- mac
    core --- mobility
    core --- auth
    core --- separation
    core --- principles
```

## 2. Stronger algorithms and AEAD

### 2.1 256-bit algorithm families

The source describes 3GPP's 6G direction as adding 256-bit algorithms and AEAD. Cellular infrastructure and protected data may remain in service for decades, so future computing capability matters. Grover's algorithm gives a theoretical quadratic speed-up for key search; it does not make current symmetric cryptography obsolete, but 256-bit keys provide additional long-term margin.

The 5G AS baseline uses 128-bit NEA confidentiality and NIA integrity algorithms. The 256-bit families identified for RAN use are:

| Family | Confidentiality algorithm | Authenticated-encryption algorithm |
| --- | --- | --- |
| SNOW 5G | 256-NEA4 | 256-NCA4 |
| AES-256 | 256-NEA5 | 256-NCA5 |
| ZUC-256 | 256-NEA6 | 256-NCA6 |

NEA algorithms provide confidentiality-only operation. The source describes NCA as supporting integrity-only protection or combined confidentiality and integrity through AEAD; accordingly, a separate NIA invocation may not be needed in native 6G operation when NCA is used for integrity protection. The referenced algorithm specifications also define corresponding NIA algorithms (see References).

### 2.2 AEAD operation

AEAD takes plaintext, a secret key, a nonce (or initialization vector), and optional Additional Authenticated Data (AAD). It returns ciphertext and an authentication tag. AAD is authenticated but remains readable. At the receiver, the matching key, nonce, and AAD are used to decrypt and verify. PDCP should release recovered plaintext to higher layers only after successful tag verification.

For traffic needing both confidentiality and integrity, a 256-NCA algorithm can combine the operations in one PDCP call instead of separate ciphering and integrity invocations. Integrity-only protection can be represented by supplying the message as AAD without plaintext input. Confidentiality-only traffic can use the appropriate 256-NEA algorithm. These modes must be mapped consistently to algorithm selection and PDCP packet contents.

### Figure 2 — AEAD encryption and authenticated output

```mermaid
flowchart LR
    p[Plaintext] --> a[AEAD]
    n[Nonce / IV] --> a
    d[AAD] --> a
    k[Secret key] --> a
    a --> c[Ciphertext]
    a --> t[Authentication<br/>tag]
    c -. Receiver decrypts<br/>and verifies .-> v[Accept plaintext<br/>only if tag verifies]
    t -. Verification<br/>input .-> v
```

### 2.3 RAN and AS-security impacts

UE and network must securely agree on the algorithm and protection mode. RRC carries the security configuration, and PDCP applies it. For combined operation, PDCP supplies the algorithm with the key and packet-specific data, including COUNT, bearer identity, transmission direction, nonce, and any associated data.

#### Figure 3 — AEAD combined-mode inputs and outputs

The input names and lengths below reproduce the parameter groups shown in the source figure. `S_LENGTH` is the input-stream length in bits; `MAC_BYTES` is the authentication-tag length in octets.

```mermaid
flowchart LR
    key["KEY<br/>256-bit key"] --> aead["AEAD / NCA"]
    packet["COUNT · BEARER · DIRECTION<br/>EXTRA_IV (nonce)"] --> aead
    mode["MODE<br/>1-bit encrypt / decrypt<br/>MAC_BYTES (tag length, octets)"] --> aead
    stream["IBS<br/>Input bit stream: message / plaintext<br/>S_LENGTH (bits)"] --> aead
    aad["AAD<br/>AAD_LENGTH (bits)"] --> aead
    aead --> obs["OBS<br/>Output bit stream:<br/>ciphertext / plaintext"]
    aead --> mac["MAC<br/>Authentication tag"]
```

For bearers requiring confidentiality and integrity, one AEAD invocation at PDCP can replace separate NEA and NIA operations. The framework can also support integrity-only protection, while confidentiality-only traffic can use NEA. Combined protection uses a dedicated AEAD key for the relevant RRC or UP context instead of separate ciphering and integrity keys.

The source also discusses authentication-tag length. Key size and tag length address different attack opportunities: a longer key does not make a short tag harder to guess. For an ideal tag, increasing MAC-I from 32 to 64 bits changes the per-attempt random-guess probability from approximately `2^-32` to `2^-64`. That adds four bytes to each packet carrying the tag, so the chosen length trades integrity margin against radio overhead.

## 3. MAC CE security

MAC CEs influence connectivity, scheduling, mobility, power use, and privacy. Example consequences of manipulation include:

- A forged Buffer Status Report (BSR) can distort scheduling.
- A changed Discontinuous Reception (DRX) command can alter sleep/wake behavior.
- A modified Timing Advance command can disrupt uplink synchronization.
- A manipulated Lower-Layer Triggered Mobility cell-switch command can cause handover failure or security-context desynchronization, particularly if lower-layer signaling carries information such as the Next Hop Chaining Counter (NCC).

MAC CE protection is described as under discussion in 3GPP. The proposed 6G direction is integrity protection for selected security-sensitive MAC CEs, with a dedicated `KMAC` in the AS key hierarchy. `KMACint` may be derived using the Physical Cell Identity (PCI), downlink Absolute Radio-Frequency Channel Number (ARFCN-DL), and integrity-algorithm identifier. A MAC-key epoch provides a MAC-specific Key Derivation Function (KDF) input, allowing a fresh key even if parent AS and cell inputs are unchanged—for example, when a UE returns to a previously used cell or DU.

The sender calculates MAC-I over the protected MAC information using `KMACint`. The receiver calculates the expected XMAC-I and processes the CE only if verification succeeds; otherwise it discards the CE. A MAC-specific COUNT provides freshness and replay protection and remains independent of PDCP COUNT. Before MAC COUNT wraps, UE and network can refresh the MAC context—for example, advance the epoch, derive a new `KMACint`, and reinitialize the counter.

Activation is after AS security activation and is controlled by the network through RRC signaling. State transitions require explicit context handling: RRC Resume can establish a fresh MAC context before protected CEs are exchanged; RRC Reestablishment does not reuse the previous MAC context. Mobility to a new MAC-security termination point also establishes a fresh context and COUNT. MAC CE integrity is not activated in limited service for unauthenticated emergency access, avoiding an extra dependency for essential connectivity.

### Figure 4 — MAC CE creation, transmission, and verification

Each transmitted MAC PDU contains a MAC Header, MAC CE, COUNT, and MAC-I. UE and access network base station (`aNB`) derive corresponding MAC-integrity keys from the AS security context; each verifies the direction received from its peer.

```mermaid
sequenceDiagram
    participant UE
    participant aNB as aNB / RAN
    Note over UE,aNB: Derive corresponding MAC-integrity keys<br/>from the AS security context
    UE->>aNB: UL MAC PDU:<br/>Header + MAC CE + COUNT + MAC-I
    Note over aNB: Verify UL MAC-I,<br/>discard the CE if<br/>verification fails
    aNB->>UE: DL MAC PDU:<br/>Header + MAC CE + COUNT + MAC-I
    Note over UE: Verify DL MAC-I,<br/>discard the CE if<br/>verification fails
```

## 4. False-base-station mitigation with signed system information

A false base station (FBS) can imitate a legitimate cell before a UE has established AS security. Potential impacts include tracking, denial of service, downgrade attempts, and battery or performance degradation. The Master Information Block (MIB) and System Information Blocks (SIBs) are broadcast before an AS context exists, so a UE may otherwise rely on modified information affecting cell selection or access.

One proposed countermeasure is a digital signature over selected SI. The aNB signs the protected information and broadcasts it with, or associated with, the SI. The UE verifies origin and integrity before trusting protected parameters. Signature-based SI protection is described as under discussion in 3GPP. Post-quantum-capable signatures may be considered, but larger signatures can increase radio overhead, latency, resource use, and UE energy consumption; algorithm and security-level choices must account for those costs.

### Figure 5 — FBS scenario and signed-SI generation

The first diagram depicts a victim UE in the presence of a false aNB and a genuine aNB. The source labels two arrows `A` and `B` but does not define them; they are therefore not assigned protocol meanings here. The second diagram shows the signature-generation inputs and the protected broadcast object.

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart LR
    subgraph scenario["(a) False-base-station scenario"]
        genuine["Genuine aNB"]
        fake["False aNB"]
        ue["Victim UE"]
        fake -->|"Potentially forged broadcast SI"| ue
        genuine -->|"Authorized broadcast SI"| ue
    end
```

```mermaid
flowchart TB
    si["Master / System Information Block"] --> sign["Security algorithm"]
    private["Private signing key"] --> sign
    sign --> sig["Digital signature"]
    si --> protected["Protected system information"]
    sig --> protected
    protected --> verify["UE verifies signature before trusting protected parameters"]
```

## 5. Key separation and independent contexts

The source identifies three related key-management concerns, all described as under discussion in 3GPP: (1) separate MAC keys from CU-terminated keys; (2) manage CP and UP key lifecycles independently; and (3) separate UP keys across CU-UP entities. The latter two can be considered independently of MAC CE protection and address existing 5G architecture concerns.

### 5.1 MAC keys in a CU-DU split

In a Centralized Unit (CU) / DU split, higher-layer RRC and PDCP functions reside in the CU, while RLC, MAC, and PHY processing are in the DU. PDCP protection terminates in the CU, so the DU need not receive the corresponding RRC or UP keys. Adding MAC-layer protection makes the DU a security termination point, requiring dedicated key material. Reusing CU-side RRC or UP keys in the DU exposes secrets to a function that does not need them; keys should be cryptographically separated and each unit should receive only the material needed for its role.

Separation also applies between DUs. On movement to a target DU, a distinct MAC context can prevent the source DU from deriving target-DU keys, while CU-side security follows its own lifecycle. This limits the consequences of a DU compromise.

### Figure 6 — Separate RRC, UP, and MAC keys

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart TB
    subgraph amfBoundary["AMF / ME security boundary"]
        amf[AMF]
    end
    subgraph ranBoundary["#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;aNB / ME security boundary"]
        ank["K_aNB / NH"]
        krrc["K_RRC"]
        kup["K_UP"]
        kmac["K_MAC"]
        ank --> krrc
        ank --> kup
        ank --> kmac
    end
    amf --> ank
```

The figure expresses the separation objective: RRC, UP, and MAC keys are distinct outputs associated with the AS security context. It does not specify complete KDF inputs or deployment procedures.

### 5.2 Independent CP and UP lifecycles

In 5G, CP and UP keys are both derived from `KgNB`; refreshing `KgNB` therefore refreshes both sets. During mobility, the CP context may change even when the UP termination point remains stable. Independent UP key lifecycle management can avoid unnecessary UP-context updates. For example, if the CU-CP changes while the CU-UP remains the same, its UP context may be retained rather than refreshed together with CP keys.

### 5.3 UP keys across CU-UP entities

Sharing the same UP key material across multiple CU-UPs can allow compromise of one entity to expose traffic protected at another. Deriving a distinct UP key for each CU-UP prevents keys at one entity from being derived from those at another, containing the impact of a single CU-UP compromise.

## 6. Summary

The proposed 6G AS-security evolution builds on 5G while extending protection to new radio functions and trust boundaries. Its main directions are 256-bit algorithm options and AEAD; integrity and replay protection for critical MAC signaling; signed SI to authenticate broadcast information before AS security is established; fresh contexts across state changes and mobility; and cryptographic separation of keys across MAC, RRC, UP, CU, DU, and CU-UP roles. Designing these protections into the initial architecture can align security with future radio services while managing overhead, key lifecycle, and termination-point risks.

## References

1. 3GPP TS 35.240, *Specification of the SNOW 5G based 256-bits algorithm set*: 256-NEA4, 256-NIA4, and 256-NCA4, Document 1, Release 18.
2. 3GPP TS 35.243, *Specification of the AES based 256-bits algorithm set*: 256-NEA5, 256-NIA5, and 256-NCA5, Document 1, Release 18.
3. 3GPP TS 35.246, *Specification of the ZUC based 256-bits algorithm set*: 256-NEA6, 256-NIA6, and 256-NCA6, Document 1, Release 18.
4. 3GPP TR 33.771, *Study on supporting AEAD algorithms*.

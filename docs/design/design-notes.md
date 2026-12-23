<h1 align="center">5G Core Security Hub — Implementation Design Notes</h1>

> **Status:** draft for review and possible later integration into the README. These notes are personal
> investigations. They are not final or authoritative project documentation and do not represent the
> objectives of any telecom operator.

## Purpose and placement

The Security Hub coordinates device-posture assessment, policy visibility, and security monitoring across a 5G core. It supplements—rather than replaces—subscriber authentication, authorization, and controls owned by each network function (NF). Keep it in the management/security plane, outside the user-data path; integrate through supported NF, platform, and operator-defined policy or telemetry interfaces. Hub integrations are design proposals, not standardized 3GPP interfaces.

## Reference paper Figure 1 — security-topic overview

Figure 1 in the reference paper is a scope overview, not a network topology. This Mermaid map preserves its four topic groups and color key; it does not imply Hub interfaces or replace the deployment views below.

```mermaid

flowchart LR
    Figure["5G core security topics"]
    SBA["Service-based architecture<br/>and Network Functions"]
    Access["UE / NG-RAN<br/>connection<br/>management<br/>and handover"]
    Mechanisms["5G security mechanisms<br/>5G-AKA<br/>control plane • user plane<br/>roaming • non-roaming"]
    CAPIF["Common API<br/>Framework<br/>and<br/>API security"]

    Figure --> SBA
    Figure --> Access
    Figure --> Mechanisms
    Figure --> CAPIF

    classDef sba fill:#f8d7da,stroke:#a33
    classDef access fill:#dbeafe,stroke:#357
    classDef mechanisms fill:#d9ead3,stroke:#385
    classDef capif fill:#fce5cd,stroke:#a63
    class SBA sba
    class Access access
    class Mechanisms mechanisms
    class CAPIF capif

```

*The paper's legend associates red with SBA/NFs, blue with UE and NG-RAN connection management, green with security mechanisms, and orange with CAPIF.*

## Hub placement, trust boundaries, and interaction

**Access, sessions, and user traffic:**

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart TB
    accTitle: Access, sessions, and user traffic
    subgraph Access["UE / RAN trust boundary"]
        UE["UE"]
        RAN["gNB"]
        UE <-->|"Radio"| RAN
    end

    App["External<br/>application"]

    subgraph Core["5G core trust boundary"]
        AMF["AMF"]
        AUSF["AUSF"]
        UDM["UDM"]
        PCF["PCF"]
        SMF["SMF"]
        UPF["UPF"]
        NEF["NEF"]
        AMF <-->|"Subscriber<br/>authentication"| AUSF
        AUSF <-->|"Authentication<br/>support"| UDM
        AMF <-->|"Access<br/>policy"| PCF
        PCF <-->|"Session<br/>policy"| SMF
    end

    DN["Data network"]
    UE -.->|"NAS via RAN"| AMF
    RAN -->|"User plane"| UPF
    SMF -->|"Session<br/>control"| UPF
    UPF --> DN
    App -->|"Authorized<br/>exposure"| NEF
```

**Security Hub evidence and enforcement** (AMF and SMF appear twice because they both send events and apply decisions):

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart TB
    accTitle: Security Hub evidence and enforcement
    subgraph Operator["Operator platform / management boundary"]
        Platform["Orchestration and<br/>attestation services"]
    end

    subgraph Sources["5G core event sources"]
        AMF["AMF"]
        SMF["SMF"]
        NRF["NRF"]
    end

        Hub["Separate security plane:<br/>Security Hub<br/>Posture • risk • audit"]
        PEP["Separate security plane:<br/>Operator-owned policy /<br/>admission enforcement points"]
        Hub -.->|"Scoped decision input"| PEP

    subgraph Targets["5G core functions that apply the decision"]
        AMF2["AMF"]
        PCF2["PCF"]
        SMF2["SMF"]
        NEF2["NEF"]
    end

    Platform -.->|"Posture evidence<br/>where available"| Hub
    AMF -.->|"Authorized<br/>outcomes / events"| Hub
    SMF -.->|"Policy /<br/>session events"| Hub
    NRF -.->|"NF identity /<br/>discovery events"| Hub
    PEP -.-> Targets
```

Subscriber authentication remains the UE–AMF/AUSF/UDM procedure. Hub posture and risk evaluation is a separate input to supported admission or policy controls; the Hub does not handle subscriber keys or authentication vectors. Dotted Hub links are illustrative, operator-defined integrations. User traffic continues through the RAN, UPF, and data network, never through the Hub.

## Runtime components

- **Integration adapters** receive events and policy context from NFs, gateways, and orchestration systems. Use versioned adapters so NF-specific details do not leak into the core policy model.
- **Identity and trust validator** validates device cryptographic identity and posture, workload identities, certificate status, attestation evidence where available, and caller identity. Preserve native 5G-AKA/EAP-AKA′ and SUCI handling; the Hub consumes authorized outcomes and does not handle subscriber keys or authentication vectors.
- **Policy engine** evaluates identity, posture, requested action, risk, and slice/tenant context against operator policy. Return a scoped decision and reason to an authorized enforcement point.
- **Telemetry collector** authenticates sources, validates event schemas, timestamps and normalizes events, and filters fields before forwarding them.
- **Correlation and detection layer** correlates policy, identity, NF, and platform events to detect abuse, unexpected NF interactions, and slice-policy violations; it can raise alerts or request a policy reevaluation.
- **Audit and security-event store** maintains access-controlled, tamper-evident decision and administrative records, with defined retention and export to the operator’s SIEM.

## NF integration and enforcement

Integrate through authenticated APIs, event subscriptions, and deployment-supported policy hooks. Enforce decisions at the NF or gateway that owns the action; do not assume the Hub can intercept every SBI request or user-plane packet.

| NF / boundary | Useful integration context | Enforcement or Hub action |
| --- | --- | --- |
| **AMF** | Registration, mobility, access outcome, and device identity/posture references | Provide a scoped device-clearance or posture/risk input to supported admission or access-policy decisions; preserve baseline subscriber authentication. |
| **AUSF / UDM** | Authorized authentication outcomes and minimum necessary subscription attributes | Validate service/workload access and audit outcomes; never ingest credentials, keys, or raw authentication vectors. |
| **SMF / UPF** | Session lifecycle, authorized counters, and policy-enforcement outcomes | Send session policy to supported SMF/PCF controls; use aggregate or sampled UPF telemetry rather than payload inspection by default. |
| **NRF** | NF registration, discovery, and consumer/producer identity | Validate NF identity and authorization, detect unexpected discovery, and audit relevant calls. |
| **PCF / NSSF** | Policy decisions, slice identifiers, and selection context | Apply scoped, slice-aware policy through supported policy interfaces and flag cross-slice violations. |
| **NEF** | External application identity, requested capability, and API outcome | Apply client authorization, request/schema validation, quotas or rate limits, and audit logging at the NEF or its API enforcement layer. |

Across these boundaries, enforcement capabilities should include caller authentication, scoped authorization, request and schema validation, rate limiting, slice-aware policy evaluation, and auditable allow/deny decisions. Use mutual authentication and least privilege for Hub connections. Keep enforcement at established control points; the Hub coordinates decisions and visibility without bypassing NF-local checks.

## Deployment and data handling

Deploy the Hub as a logically separate security-plane service, decomposed into independently scalable adapters/collectors, policy and detection services, and protected audit storage. Run redundant instances across failure domains; isolate administration from NF-facing interfaces; protect service-to-service connections; and use explicit health, timeout, and unavailable-policy behavior configured by the operator. Keep decision interfaces small and asynchronous telemetry off latency-sensitive NF paths.

Collect only fields needed for a defined policy or detection purpose. Prefer pseudonymous device/subscriber references, identifiers scoped to the operator, event type, time, NF identity, slice context, decision, and reason over SUPI/SUCI values, credentials, full request bodies, or user-plane payloads. Redact or tokenize identifiers at ingestion where feasible, restrict access by role and purpose, encrypt data in transit and at rest, and apply documented retention/deletion limits. Treat exported telemetry and derived alerts as sensitive.

## Extensibility

Define stable internal event and policy schemas, with versioned adapters for NF/API variations and explicit handling of unknown fields or unsupported versions. Keep detectors and enforcement connectors replaceable. Track applicable 3GPP releases and deployment capabilities, and verify each integration against the operator’s supported interfaces; do not assume a future standard or optional feature is universally available.

## README diagram guidance

When this draft is reviewed for possible README integration, include implementation-focused views showing:

- Security Hub placement alongside 5G core NFs, outside the user-data path.
- Trust boundaries between NFs, the Hub, platform services, and external applications.
- Authentication and authorization flow, distinguishing subscriber authentication from NF/client and device-posture checks.
- The slice-aware enforcement path from context and policy decision to the enforcing NF.
- The telemetry-to-detection pipeline, including minimization, correlation, alerting, and audit storage.

## Other repository design diagrams

The complete design document (`docs/README.md`) contains additional views whose distinctions should be retained when implementing or expanding these notes:

| Existing design view | Design detail to retain |
| --- | --- |
| 5G SA access/session and supporting-service diagrams (Diagrams 1–3) | Separate user traffic from control/SBI paths; include authentication, discovery, slice selection, and optional SMSF / 5G-EIR functions when needed. |
| 5G Hub observation/enforcement and EPC views | Observe authorized events and enforce through supported NF or gateway controls. EPS-AKA via MME/HSS remains distinct from Hub posture checks. |
| EPC-anchored EN-DC and mission-critical guidance | EN-DC adds an NR leg but does not make EPC access 5G-SA authentication; bearer paths are deployment-dependent, and service security needs its own endpoints and controls. |
| ZTA/ZTNA layout and 5G attack-boundary diagram (Diagram 5) | Keep privileged operator access on the management path, separate from user traffic; correlate risk with NF, interface, plane, slice, and evidence confidence. |

## How to isolate unverified/untrusted devices in a _Quarantine Slice_ before granting access to the Production PS Domain.

The proposed approach has three stages:

1. **On-device gating:** a bootstrap AI agent uses eBPF to lock down sockets at kernel level, so no other on-device agent can reach the network yet.
2. **5G core signaling:** the device first receives only a quarantine slice. After its attestation is verified, the core updates its allowed slice to the production PS domain, as shown below.
3. **Continuous integrity:** an MLOps pipeline keeps checking device integrity after access is granted.

Simulated behaviour for this flow will be added to this repository. The existing [`run_simulation.py`](../../examples/run_simulation.py) example covers only signed device clearance and telemetry-based blocking.

```text

[User Device / UE]                [5G Core: AMF / SMF / PCF]              [Attestation & Policy Engine]
       |                                       |                                       |
       |                                       |                                       |
       |--- 1. Registration Request ---------->|                                       |
       |    (Requested S-NSSAI: Quarantine)    |                                       |
       |<-- 2. Registration Accept ------------|                                       |
       |    (PDU Session: Quarantine DNN)      |                                       |
       |                                       |                                       |
       |=== 3. Request Nonce & Send Signed EAT Token (Over Quarantine Slice) =========>|
       |                                       |                                       |
       |                                       |       4. Verify Hardware Signature    |
       |                                       |       5. Evaluate OPA Security Policy |
       |                                       |          (Trust Score >= 0.90)        |
       |                                       |                                       |
       |                                       |<---- 6. Npcf_PolicyAuthorization -----|
       |                                       |       (Update UE Slice/DNN Profile)   |
       |<-- 7. UE Configuration Update --------|                                       |
       |    (Allowed S-NSSAI: Production PS)   |                                       |
       |                                       |                                       |
       |--- 8. PDU Session Est. Request ------>|                                       |
       |    (DNN: internet / enterprise-ps)    |                                       |
       |<-- 9. PDU Session Est. Accept --------|                                       |
       |                                       |                                       |
       | [Bootstrap Agent Unlocks eBPF Map]    |                                       |
       |========= 10. Other On-Device Agents Access PS Domain ========================>|

```

## Reference

- [A Systematic Analysis of 5G Networks With a Focus on 5G Core Security](../../references/research/A_Systematic_Analysis_of_5G_Networks_With_a_Focus_.pdf)

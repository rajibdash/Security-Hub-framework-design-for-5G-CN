<h1 align="center">Security Hub framework design for 5G core networks (draft)</h1>

This document proposes a Network Security Hub that assesses and clears devices before they access a 5G SA core network. It also covers applicable 4G/LTE-to-5G mobility cases.

**Cryptographic device identification** is one necessary input to each access decision: it links a verified device identity to the decision made about that device. It does not replace baseline subscriber authentication, authorization, or ongoing security monitoring. The Security Hub also gates all on-device agents to protect the packet-switched (PS) domain.

**NOTE:** This work also considers **bit-flipping attacks**, in which an attacker alters individual bits in 5G/6G protocol data, AI models, or over-the-air (OTA) waveforms to corrupt data. Bad actors could use such an attack to deceive an AI system, including a multi-agent system, and cause it to act on false information. The open question is how to prevent such attacks or limit their effect. The [bit-flip simulation design](design/ota-bit-flip-simulation-design.md) examines it for encrypted user-plane traffic.

## Security technology recommendations

| Layer | Recommended technologies |
| --- | --- |
| Device and identity | PKI, certificate lifecycle management, HSM/TPM/secure element, secure boot, remote attestation, EDR/MTD where supported |
| Access and transport | Firewalls, microsegmentation, IDS/IPS/NDR, mutual TLS, IPsec or equivalent transport protection, rate limiting, anti-DDoS controls |
| 5G core and services | API gateway, WAF/API security, service mesh policy, HSM-backed key management, least-privilege IAM, container/runtime security |
| Security Hub and operations | SIEM, SOAR, PAM, UEBA/risk analytics, immutable logging/WORM storage, time synchronization, log integrity controls |
| Governance and recovery | Backup encryption, tested recovery, signed SBOMs, supply-chain provenance, vulnerability management, configuration drift detection, security testing |

### Recommended control intent

- Use identity and key-management controls to establish and protect trusted device, user, workload, and API identities.
- Apply segmentation, transport protection, detection, and rate limiting at trust boundaries to contain abuse and lateral movement.
- Enforce least privilege and API/service policies across 5G core and Hub services.
- Centralize monitoring and response while protecting privileged access, logs, backups, and software supply-chain evidence.

## Security objectives

The design targets alignment with 3GPP, GSMA, ETSI, NIST, and ISO/IEC 27001 security requirements. It applies defense in depth across the device, access network, 5G core, cloud/virtualization, management, and governance planes.

## Security technologies in detail

The architecture should be implemented with layered security technologies rather than relying on any single control. The following recommendations map to the Hub and the surrounding 5G/EPC environment.

### Device and identity technologies

- **PKI** for device, operator, workload, and API identities.
- **Certificate lifecycle management** for issuance, rotation, renewal, revocation, and trust-store control.
- **HSM, TPM, secure element, or TEE** to protect private keys and support attestation where hardware allows it.
- **Device posture / EDR / mobile threat defense** where the endpoint class supports it.
- **Secure boot and remote attestation** for trusted startup and integrity verification.

### Access, transport, and perimeter technologies

- **Mutual TLS (mTLS)** for service-to-service authentication in SBI and Hub integrations.
- **IPsec or equivalent transport protection** where trust boundaries require network-layer confidentiality/integrity.
- **Firewalls and microsegmentation** between device, RAN, core, management, tenant, and cloud zones.
- **IDS/IPS/NDR** at ingress/egress and east-west boundaries to detect signaling abuse, lateral movement, and protocol anomalies.
- **Rate limiting and anti-DDoS controls** for signaling storms, API abuse, and brute-force attempts.

### 5G core, API, and platform technologies

- **API gateway / service mesh policy enforcement** for authentication, authorization, schema validation, and traffic shaping.
- **WAF / API security controls** for NEF, AF, and exposed management APIs.
- **HSM-backed key management** for NF credentials, signing keys, and sensitive secrets.
- **Least-privilege IAM** with strong authentication for NF administrators and automation identities.
- **Container and runtime security** for CNFs, orchestration, admission control, image verification, and runtime threat detection.

### Security Hub and operations technologies

- **SIEM** to aggregate, normalize, correlate, and retain security telemetry.
- **SOAR** to automate triage, containment, approval workflows, and response playbooks.
- **PAM** for privileged operator and administrator access to the Hub and supporting platforms.
- **UEBA / risk analytics** to score device, session, NF, and operator behavior.
- **Immutable logging / WORM storage** for audit-grade evidence.
- **Time synchronization and log integrity controls** for trusted event correlation.

### Governance, recovery, and assurance technologies

- **Backup encryption and tested recovery** for Hub, policy, identity, and telemetry services.
- **Signed SBOMs and supply-chain provenance** for software, images, and ML artifacts.
- **Vulnerability management and patch orchestration** across infrastructure and workloads.
- **Configuration baselines and drift detection** for telecom and cloud assets.
- **Security testing and continuous assurance** including control validation, red-team/blue-team exercises, and recovery drills.

## Current Best Thinking

The goal is an end-to-end security architecture for public safety, mission-critical communications, and telecom infrastructure. The scope covers 4G/LTE, 5G, RAN, EPC/5GC, IMS, OSS/BSS, and Non-Terrestrial Networks (NTN).

- **Path to 6G:** the same security infrastructure should scale and extend to __6G security__, because 6G targets AI-based network operation across cluster deployments.
- **Larger attack surface:** AI-based access and operation add attack surfaces across existing network services and applications. Security policies must therefore adapt to changes in network state and AI-agent behaviour. This also applies to hybrid models that use vendor- or operator-specific information for authorization.
- **AI security and safety:** the small and large language models (SLMs/LLMs) used in the network must themselves be kept secure and safe.
- **Cyberphysical security:** in an AI-native RAN, agents and their operations are integrated with the physical layer, so digital compromise can have physical effects.
- **Rogue agents:** an on-device AI agent can become rogue at any point during network operation. Public-safety deployments need clear guidance and stronger controls for this case.

**AI and non-AI clusters:** non-AI clusters keep using legacy encryption methods, so their compute needs stay at the baseline. AI clusters need the additional controls described above.

## Layered architecture and controls

| Layer | Security controls |
| --- | --- |
| Device and identity | Verify device credentials and cryptographic signatures, certificate validity and revocation, secure boot/attestation where supported, and software/inventory status. Bind identities to PKI, HSM-backed keys, and posture signals. |
| Access and transport | Apply 5G authentication and key-management procedures, mutual authentication where supported, protected signaling/user-plane transport, segmentation, and rate limits. Do not trust transport alone; combine **firewalls**, **IDS/IPS**, and **encryption** at boundaries. |
| 5G core and services | Enforce least-privilege authorization between network functions, secure service-based interfaces, validate API inputs, protect credentials and keys, and isolate tenants and workloads. Use **mTLS**, **API gateway**, **WAF/API security**, **HSM**, and **service-mesh policy** where appropriate. |
| Cloud, virtualization, and supply chain | Harden hosts and containers, restrict administrative interfaces, separate management and workload planes, maintain signed and traceable software artifacts, and verify builds and images. Use **EDR/XDR**, **container runtime security**, **SBOM/provenance**, and **configuration drift detection**. |
| Security Hub and operations | Centralize policy decisions and auditable security events; protect the Hub as a critical control plane; use role separation, strong administrator authentication, tamper-evident logging, **SIEM**, **SOAR**, **PAM**, and **UEBA** for detection and response. Use **ZTNA** for privileged and remote access to the Hub and telecom operations environment. |
| Governance and recovery | Maintain risk assessments, asset ownership, incident response and recovery plans, access reviews, evidence of control operation, and continual improvement. Apply information protection, backup encryption, key rotation, and disaster recovery testing. |

## Core network architectures and flows

The diagrams below cover the main functions and end-to-end paths for **non-roaming 5G standalone (SA)** and **4G/LTE Evolved Packet Core (EPC)** access.

These are logical reference architectures, not deployment inventories or exhaustive maps of every optional 3GPP interface. Functions may be distributed or combined; roaming, interworking, non-3GPP access, and local breakout can add additional paths.

**How to read the diagrams**

- **Solid links:** standardized connectivity, labeled with the interface and its purpose.
- **Dotted links:** logical signaling or the proposed Security Hub integration, as labeled.
- **Arrows:** interaction paths, not a message sequence. User traffic is bidirectional.
- **Short node labels:** function acronyms and roles; full names appear below each view.

The 5G architecture is split into two complementary views to keep the access/session path separate from supporting services. Neither view places the Security Hub in the user-data path.

### 5G SA Core network

#### Diagram 1. Access, sessions, policy, and user traffic

```mermaid
flowchart TB
    UE5["UE<br/>Device"]
    gNB["gNB<br/>5G base station"]
    AMF["AMF<br/>Access and mobility"]
    SMF["SMF<br/>Sessions"]
    PCF["PCF<br/>Policy"]
    UPF["UPF<br/>Packet forwarding"]
    DN5["DN<br/>Internet / enterprise / IMS"]
    Hub5["Proposed Security Hub<br/>Posture / risk / audit"]

    UE5 <-->|"Uu: radio"| gNB
    UE5 -.->|"N1: NAS<br/>via gNB"| AMF
    gNB <-->|"N2: access<br/>signaling"| AMF
    gNB <-->|"N3: GTP-U<br/>data"| UPF
    AMF <-->|"N11: session<br/>setup"| SMF
    AMF <-->|"N15: access<br/>policy"| PCF
    PCF <-->|"N7: session<br/>policy"| SMF
    SMF <-->|"N4: PFCP<br/>rules"| UPF
    UPF <-->|"N6: data"| DN5
    Hub5 -.->|"Proposed<br/>policy input"| PCF
```

*5G SA access/session view: AMF coordinates access, SMF manages sessions, and UPF forwards user traffic.*

- **Registration:** UE → gNB → AMF; N1 is a logical UE–AMF association carried over the radio and N2 path, not a direct physical connection.
- **Session and policy:** AMF → SMF; PCF supplies access/session policy, and SMF installs UPF rules.
- **User traffic:** UE ↔ gNB ↔ UPF ↔ DN. AMF, SMF, and the service-based interfaces (SBI) do not forward user payload.
- **Hub integration:** the dotted policy input is operator-defined, **not a standardized 3GPP interface**.

**Function names:** 
* UE — User Equipment 
* AMF — Access and Mobility Management Function
* SMF — Session Management Function 
* PCF — Policy Control Function 
* UPF — User Plane Function 
* DN — Data Network

#### Diagram 2. Authentication, discovery, and supporting services

```mermaid
flowchart LR
    AMF["AMF"]
    SMF["SMF"]
    PCF["PCF"]
    AUSF["AUSF<br/>Authentication"]
    UDM["UDM<br/>Subscriber data"]
    UDR["UDR<br/>Data repository"]
    NRF["NRF<br/>NF discovery"]
    NSSF["NSSF<br/>Slice selection"]
    CHF["CHF<br/>Charging"]
    AF5["AF<br/>Application"]
    NEF["NEF<br/>Controlled exposure"]

    AMF <-->|"Nnrf:<br/>discovery"| NRF
    AMF <-->|"N22: slice<br/>selection"| NSSF
    AMF <-->|"N12:<br/>authentication"| AUSF
    AUSF <-->|"N13: auth<br/>support"| UDM
    AMF <-->|"N8:<br/>subscription"| UDM
    SMF <-->|"N10: session<br/>data"| UDM
    SMF <-->|"Nchf:<br/>charging"| CHF
    UDM <-->|"N35: data<br/>access"| UDR
    PCF <-->|"N36: policy<br/>data"| UDR
    NEF <-->|"N37: data<br/>access"| UDR
    AF5 <-->|"N5: trusted<br/>AF policy"| PCF
    AF5 <-->|"Authorized<br/>exposure"| NEF
```

*5G SA supporting-services view: authentication, subscriber data, slice selection, discovery, charging, and application exposure.*

- **Authentication:** AMF → AUSF → UDM; device posture supplements subscriber authentication.
- **Discovery:** the AMF–NRF link is representative; NFs register and discover authorized services through NRF.
- **Applications:** trusted AFs can use N5; external/untrusted AF access is mediated by NEF with authorization and filtering.

**Function names:** AUSF — Authentication Server Function; UDM — Unified Data Management; UDR — Unified Data Repository; NRF — Network Repository Function; NSSF — Network Slice Selection Function; CHF — Charging Function; AF — Application Function; NEF — Network Exposure Function.

**SBI routing:** NF consumers invoke producer services directly or indirectly through an optional Service Communication Proxy (SCP), according to the deployment model. There is no extra network function inserted into the user-data path.

Producer API names are **Namf, Nsmf, Nnssf, Nnrf, Nausf, Nudm, Npcf, Nudr, Nnef, and Nchf**. Reference-point labels in the diagrams identify key NF relationships; the flow details below pair them with the relevant procedures.

##### 5G SA diagram scope note

The SA diagrams above are **intentionally simplified** for readability. They show the primary access, session, policy, subscriber-data, discovery, charging, and exposure functions, but they are **not exhaustive**.

The following 5GC network elements are not shown in the first two diagrams because they were omitted for visual clarity or because they are supporting functions that can be added in expanded views:

- **SMSF** — Short Message Service Function, support for SMS-based services
- **5G-EIR-BE** — 5G Equipment Identity Register back-end
- **5G-EIR-FE** — 5G Equipment Identity Register front-end

These functions are valid parts of the 5G core ecosystem and may be relevant in deployments, but they were kept out of the main access/session diagrams to avoid overcrowding.

#### Diagram 3. Expanded 5G core supporting-services view including omitted functions

```mermaid
flowchart TB
    AMF["AMF<br/>Access and<br/>mobility"]
    SMF["SMF<br/>Sessions"]
    SMSF["SMSF<br/>SMS session<br/>support"]
    AUSF["AUSF<br/>Authentication"]
    UDM["UDM<br/>Subscriber data"]
    UDR["UDR<br/>Data repository"]
    NRF["NRF<br/>NF discovery"]
    NEF["NEF<br/>Controlled<br/>exposure"]
    NSSF["NSSF<br/>Slice<br/>selection"]
    PCF["PCF<br/>Policy"]
    CHF["CHF<br/>Charging"]
    EIRBE["5G-EIR-BE<br/>Backend"]
    EIRFE["5G-EIR-FE<br/>Frontend"]
    AF5["AF<br/>Application"]

    EIRBE <-->|"equipment<br/>identity query"| EIRFE
    EIRFE <-->|"policy /<br/>screening"| AMF
    SMSF <-->|"SMS policy /<br/>procedures"| AMF
    NRF <-->|"Nnrf"| AMF
    NSSF <-->|"N22"| AMF
    AMF <-->|"N12"| AUSF
    AUSF <-->|"N13"| UDM
    AMF <-->|"N8"| UDM
    CHF <-->|"Nchf"| SMF
    SMF <-->|"N10"| UDM
    UDM <-->|"N35"| UDR
    AF5 <-->|"N5"| PCF
    PCF <-->|"N36"| UDR
    NEF <-->|"N37"| UDR
```

*Expanded supporting-services view: this adds SMSF and 5G-EIR front-end/back-end functions without changing the main access/session view.*

##### Why these functions were not in the first diagram

- **SMSF** is an auxiliary service-support function rather than a primary access/session controller.
- **5G-EIR-BE / 5G-EIR-FE** are specialized equipment-identity functions and would have made the main SA diagram too dense.
- The README keeps the first SA diagram focused on the most common access/session path and uses the supporting-services diagram for identity, discovery, policy, and exposure functions.

#### 5G SA flow details

##### Discovery and slice selection

NFs register profiles and service availability with the NRF and discover authorized producers using **Nnrf**. The AMF consults the NSSF using **N22 / Nnssf** for slice selection; subscription, availability, and policy data support the decision.

##### Registration and authentication

UE sends a NAS Registration Request over **N1**, relayed by the gNB over **N2 (NGAP / SCTP)**. The AMF coordinates identity, authentication, NAS security, subscription checks, and registration acceptance.

AMF invokes AUSF over **N12 / Nausf**; AUSF uses UDM over **N13 / Nudm** for authentication support. UDM's authentication credential processing function (ARPF) handles home-network credentials.

**5G-AKA or EAP-AKA'**, as applicable, establishes authenticated access and key material. NAS and access-stratum security are activated in their respective procedures. Device posture does not replace subscriber authentication; it supplements it.

##### PDU session establishment

UE requests a PDU session through AMF; AMF invokes SMF over **N11 / Nsmf**. SMF obtains session subscription data through **N10 / Nudm**, selects a UPF, and establishes **N4 / PFCP** rules.

N1/N2 session signaling configures UE and gNB resources and N3 tunnel information before user traffic is forwarded.

##### Policy, application influence, and charging

- **Access and session policy:** AMF obtains access/mobility policy over **N15 / Npcf**; SMF obtains session policy over **N7 / Npcf**.
- **Repository access:** PCF uses **N36 / Nudr**, UDM uses **N35 / Nudr**, and NEF can use **N37 / Nudr** for authorized repository access.
- **Application influence:** a trusted AF can use **N5** toward PCF; external/untrusted AF access is mediated by NEF with authorization and filtering.
- **Charging:** SMF exchanges charging requests and usage information with CHF over **Nchf**. UPF usage reporting reaches SMF over N4; charging can affect session handling according to operator policy.

##### User-plane forwarding and lifecycle

**UE ↔ gNB ↔ UPF ↔ DN** uses Uu, **N3 / GTP-U**, and **N6**. SMF programs packet detection, forwarding, QoS enforcement, and usage reporting in UPF over N4; multiple UPFs may add **N9 / GTP-U** for inter-UPF paths.

Mobility updates tunnels, and session release removes the associated resources and forwarding state. AMF, SMF, and the SBI are not in the user-data path.

#### Diagram 4. Security Hub observation and enforcement in 5G

```mermaid
flowchart LR
    Hub5["Security Hub"]
    PCF["PCF"]
    SMF["SMF"]
    UPF["UPF"]
    Telemetry["Telemetry /<br/>audit / posture"]
    Controls["Policy and<br/>admission controls"]

    Telemetry -.-> Hub5
    Hub5 -.-> Controls
    Controls -.-> PCF
    Controls -.-> SMF
    Controls -.-> UPF
```

- **Observe:** collect authorized NF/API security events, device-attestation results where supported, and user-plane anomaly/usage telemetry through operator-defined management and analytics integrations.
- **Enforce:** feed risk decisions into policy and admission controls through supported integration points. PCF/SMF and UPF remain responsible for standard policy/session enforcement.
- **Protect interfaces:** protect SBI with authenticated, authorized service access, TLS and applicable OAuth 2.0 controls. Protect N2/N3/N4 transport according to trust boundaries, restrict exposure, and monitor anomalies.
- **Minimize sensitive data:** do not export subscriber keys or raw authentication vectors to the Hub; minimize identity and traffic metadata.

##### 5GC function coverage table

| Function | Where it appears | Notes |
| --- | --- | --- |
| AMF | Diagram 1, Diagram 2, Diagram 3, text | Primary access and mobility control function. |
| SMF | Diagram 1, Diagram 2, Diagram 3, text | Primary session management function. |
| SMSF | Diagram 3, text | Added in the expanded supporting-services view. |
| AUSF | Diagram 2, Diagram 3, text | Authentication support. |
| UDM | Diagram 2, Diagram 3, text | Subscriber data and auth support. |
| UDR | Diagram 2, Diagram 3, text | Shared data repository. |
| NRF | Diagram 2, Diagram 3, text | NF discovery. |
| NEF | Diagram 2, Diagram 3, text | Controlled exposure. |
| NSSF | Diagram 2, Diagram 3, text | Slice selection. |
| PCF | Diagram 1, Diagram 2, Diagram 3, text | Policy control. |
| CHF | Diagram 2, Diagram 3, text | Charging. |
| AF | Diagram 2, Diagram 3, text | Application function. |
| 5G-EIR-BE | Diagram 3, text | Equipment identity register back-end. |
| 5G-EIR-FE | Diagram 3, text | Equipment identity register front-end. |

### 4G/LTE EPC Core network

#### Attach, bearers, IMS, and user traffic

**Attach, bearers, and user traffic:**

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart TB
    accTitle: 4G/LTE EPC: attach, bearers, and user traffic
    subgraph Access4G["Device and E-UTRAN"]
        UE4["UE<br/>Device"]
        eNB["eNodeB<br/>LTE base station"]
    end

    subgraph Control4G["#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;EPC control"]
        MME["MME<br/>Mobility and attach"]
        HSS["HSS<br/>Subscriber and auth data"]
    end

    subgraph Gateways4G["EPC gateways#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;"]
        SGW["SGW<br/>Serving gateway"]
        PGW["PGW<br/>PDN gateway / PCEF"]
    end

    DN4["PDN<br/>Internet / enterprise<br/>(external networks and services)"]

    UE4 <-->|"LTE-Uu: radio"| eNB
    UE4 -.->|"NAS: via eNodeB"| MME
    eNB <-->|"S1-MME: attach<br/>signaling"| MME
    MME <-->|"S6a: authentication"| HSS
    MME <-->|"S11: bearer<br/>control"| SGW
    eNB <-->|"S1-U: GTP-U data"| SGW
    SGW <-->|"S5: control + data"| PGW
    PGW <-->|"SGi: IP data"| DN4
```

**Policy, IMS, and the Security Hub** (PGW and HSS are the same functions as above):

```mermaid
flowchart TB
    accTitle: 4G/LTE EPC: policy, IMS, and the Security Hub
    Hub4["Proposed Security Hub<br/>Posture / risk / audit"]
    PCRF["PCRF<br/>Policy and charging"]
    PGW["PGW<br/>PDN gateway / PCEF"]
    IMS["IMS<br/>Includes P-CSCF"]
    HSS["HSS<br/>Subscriber and auth data"]

    Hub4 -.->|"Proposed policy input"| PCRF
    PCRF <-->|"Gx: policy rules"| PGW
    IMS <-->|"Rx: media policy"| PCRF
    PGW <-->|"SGi: IMS connectivity"| IMS
    IMS <-->|"Cx: subscriber services"| HSS
```

*4G/EPC view: MME handles attach, SGW/PGW provide packet connectivity, and PCRF supplies bearer policy. IMS is an optional service branch.*

- **Attach and authentication:** UE → eNodeB → MME; MME obtains authentication and subscription data from HSS.
- **Bearers and policy:** MME controls bearer setup through SGW/PGW; PCRF supplies rules to PGW.
- **User traffic:** UE ↔ eNodeB ↔ SGW ↔ PGW ↔ external PDN or IMS. MME, HSS, and PCRF do not forward user payload.
- **IMS:** Rx carries P-CSCF media-policy requirements; Cx connects I-CSCF/S-CSCF subscriber services to HSS.
- **Hub integration:** the dotted policy input is operator-defined, **not a standardized 3GPP interface**.

**Function names:** MME — Mobility Management Entity; HSS — Home Subscriber Server; SGW — Serving Gateway; PGW — PDN Gateway; PDN — Packet Data Network; PCRF — Policy and Charging Rules Function.

This shows the **GTP-based EPC option with integrated gateway control/user-plane functions**. S5 connects SGW and PGW within a PLMN; **S8** is the corresponding inter-PLMN reference point for applicable roaming deployments.

IMS is an optional service domain reached through packet connectivity, not a mandatory hop for Internet traffic. Its internal CSCF/media architecture is abbreviated.

#### EPC flow details

##### EPS attach and authentication

UE sends a NAS Attach Request via eNodeB and **S1-MME (S1AP / SCTP)** to MME. MME coordinates identity, security, and location registration with HSS over **S6a / Diameter**; subscription and APN authorization are part of the attach procedure.

MME retrieves authentication vectors from HSS over S6a and conducts **EPS-AKA** with UE. The resulting key hierarchy supports NAS security between UE/MME and access-stratum security between UE/eNodeB.

The Hub's posture checks supplement, but do not replace, subscriber authentication.

##### PDN connection and default bearer

Typically alongside initial attach, MME selects SGW/PGW and sends a Create Session request over **S11 / GTPv2-C**; SGW forwards it over **S5 / GTPv2-C** to PGW. PGW allocates the UE's PDN address and default bearer parameters.

MME/eNodeB establish the radio and S1 bearer resources, and S11 bearer updates convey tunnel endpoints. Attach Accept/default EPS bearer activation completes connectivity.

##### Policy and dedicated bearers

PCRF supplies policy and charging-control rules over **Gx / Diameter** to the PCEF in PGW. When authorized QoS needs a dedicated bearer, PGW initiates bearer creation along this control path:

**PGW → S5/S8 → SGW → S10/S11 → MME → S1-MME → eNodeB**, with NAS bearer signaling to UE.

##### IMS voice and multimedia

UE obtains IMS PDN connectivity, then performs SIP registration through P-CSCF toward the IMS core. IMS authentication/subscriber services use **Cx** between I-CSCF/S-CSCF and HSS, distinct from EPS attach.

P-CSCF supplies media-session requirements over **Rx / Diameter** to PCRF; Gx rules can trigger dedicated bearers for VoLTE media. SIP and media use packet bearers, not MME's signaling path.

##### User-plane forwarding and lifecycle

**UE ↔ eNodeB ↔ SGW ↔ PGW ↔ external PDN/IMS** uses LTE-Uu, **S1-U / GTP-U**, **S5 / GTP-U**, and **SGi / IP**. SGW anchors access mobility; PGW provides PDN connectivity and policy enforcement.

Handover/path-switch procedures update tunnels, and detach/PDN disconnection releases bearers and gateway state.

#### Security Hub observation and enforcement in EPC

- **Observe:** correlate authorized MME/HSS authentication events, Diameter and GTP signaling anomalies, gateway telemetry, and IMS events.
- **Enforce:** apply risk decisions through operator-supported admission and PCRF/PCEF policy integrations. Do not insert the Hub as an undocumented S1/S6a/Gx intermediary.
- **Protect interfaces:** filter and rate-limit Diameter/GTP at trust boundaries, secure transport and administrative access, segment control/user/IMS domains, and protect subscriber identifiers and keys.
- **Protect applications:** LTE radio user-plane protection is not equivalent to end-to-end application protection; apply appropriate transport/application security beyond the radio link.

### EN-DC connectivity (5G NSA with EPC)

**E-UTRA–NR Dual Connectivity (EN-DC)** is a 5G non-standalone (NSA) arrangement in which an LTE eNB is the master node (MN/MeNB) and an NR en-gNB is the secondary node (SN/SgNB). The UE remains anchored to the EPC: its control-plane connection reaches the MME through the eNB over S1-MME. EN-DC is dual connectivity, not 5GC/SA registration and not simply an LTE-to-NR handover.

The baseline is EPS attach and EPS-AKA using the MME and HSS. Adding an NR secondary leg does not itself introduce AUSF/AMF, SUCI, 5G-AKA, or 5G-SA security guarantees. NGEN-DC and NE-DC are distinct dual-connectivity arrangements involving 5GC and are outside this EPC-anchored diagram.

#### EN-DC situation and bearer-dependent paths

- **LTE-only attachment:** the UE initially attaches through LTE; EPS authentication, EPC control, and LTE user-plane connectivity operate without an NR secondary node.
- **NR secondary addition:** when UE capability, NR coverage, admission policy, and the applicable security-context checks permit, the network adds or configures an en-gNB secondary node over X2. The LTE eNB remains the master and EPC control anchor.
- **Concurrent LTE/NR data:** configured master-cell-group (MCG), secondary-cell-group (SCG), or split bearers can use LTE, NR, or both radio legs. The user-plane route depends on bearer configuration: traffic may pass through the master over X2-U, or an NR bearer may use an en-gNB S1-U connection to the SGW where configured. The diagram shows alternatives, not simultaneously active paths in every deployment.
- **Modification, release, or NR coverage loss:** the network may change or release the NR secondary leg. Service can continue on LTE if LTE coverage, capacity, bearer configuration, and operator policy permit it. Loss of the LTE master/anchor is not automatically survivable by NR.
- Deployments commonly called **options 3, 3a, and 3x** differ in user-plane split/forwarding and S1-U termination. Select paths per the deployed profile and bearer; do not infer that every option uses every route shown.

#### Diagram EN-DC. EPC-anchored dual connectivity

**Radio access, control, and bearers:**

```mermaid
flowchart TB
    accTitle: Diagram EN-DC. Radio access, control, and bearers
    UEENDC["UE"]
    MNENDC["LTE eNB<br/>Master node (MN/MeNB)"]
    SNENDC["NR en-gNB<br/>Secondary node (SN/SgNB)"]
    MMEENDC["MME"]
    HSSENDC["HSS"]
    SGWENDC["SGW"]

    UEENDC <-->|"LTE-Uu"| MNENDC
    UEENDC <-->|"NR-Uu<br/>(when configured)"| SNENDC
    MNENDC <-->|"X2-C / X2AP<br/>X2-U / GTP-U<br/>(bearer-dependent)"| SNENDC
    MNENDC <-->|"S1-MME / S1AP"| MMEENDC
    MMEENDC <-->|"S6a / Diameter"| HSSENDC
    MMEENDC <-->|"S11 / GTPv2-C"| SGWENDC
    MNENDC <-->|"S1-U / GTP-U"| SGWENDC
    SNENDC <-->|"Optional S1-U / GTP-U<br/>for configured bearer"| SGWENDC
```

**Services, policy, and the Security Hub** (the eNB, en-gNB, and SGW are the same nodes as above):

```mermaid
flowchart TB
    accTitle: Diagram EN-DC. Services, policy, and the Security Hub
    MNENDC["LTE eNB<br/>Master node (MN/MeNB)"]
    SNENDC["NR en-gNB<br/>Secondary node (SN/SgNB)"]
    HUBENDC["Proposed Security Hub<br/>Telemetry / risk"]
    PCRFENDC["PCRF"]
    SGWENDC["SGW"]
    PGWENDC["PGW / PCEF"]
    MCSVCENDC["MC services network<br/>MCPTT / MCVideo /<br/>MCData / dispatcher"]

    MNENDC -.->|"Operator management<br/>telemetry"| HUBENDC
    SNENDC -.->|"Operator management<br/>telemetry"| HUBENDC
    HUBENDC -.->|"Operator-defined<br/>risk/policy input"| PCRFENDC
    PCRFENDC <-->|"Gx / Diameter policy"| PGWENDC
    SGWENDC <-->|"S5 / GTP-C and GTP-U"| PGWENDC
    PGWENDC <-->|"SGi / IP"| MCSVCENDC
```

Solid links are standardized interfaces; dotted Hub links are illustrative, operator-defined integrations using supported management or policy interfaces. X2-U and the secondary-node S1-U route are bearer-dependent; the diagram is illustrative, not a message sequence or a claim that all routes are active. The Security Hub is not in the user-data path and is not an inline X2/S1 intermediary. EN-DC has no en-gNB S1-MME, N2, or N3 connection in this EPC architecture.

#### Mission-critical communication security

**Yes.** Add an application/service security layer for mission-critical communications (MCX), because EPS access security and radio-link protection do not provide end-to-end service protection. Treat this as a layered, threat-model-based recommendation; it is not a claim that every control or product below is mandated by 3GPP. EN-DC adds LTE-anchor, X2, and dual-RAN trust boundaries. Radio, transport, and application encryption have distinct endpoints and termination points: hop-by-hop TLS or network protection is not automatically end-to-end encryption (E2EE).

EN-DC security context and key derivation are EPS-based under TS 33.401. Do not assume user-plane integrity is universally absent or universally active: support and activation depend on the applicable release, UE/network capabilities, bearer, and PDCP termination. Verify deployed behavior and retain appropriate application-layer protection. Never expose subscriber or RAN keys to the Hub.

| Threat or gap | Additional controls | Placement | Validation and evidence |
| --- | --- | --- | --- |
| SIM/device identity is not MC service identity or authorization | Authenticate MC service users; authorize roles, groups, and service actions separately from EPS subscriber authentication. PKI or attestation may supplement EPS authentication, not act as generic enterprise NAC on public radio access. | MC service clients, identity services, MC server | Test role/group boundaries, join/leave, lost-device revocation, and audit records. |
| Signaling, media, or data exposed beyond radio protection | Apply TS 33.180-aligned protection and E2EE where supported and required; document actual endpoints and trusted MC server, interworking, and recording termination. TLS protects only to its termination point. | MC client-to-service and inter-MC interfaces | Verify negotiated mechanisms, endpoint identities, termination exceptions, and downgrade behavior. |
| Group key compromise, stale membership, or unavailable KMS | Govern key issuance, rotation/rekey, revocation, and recovery; protect critical server keys with HSM-backed storage and UE keys with platform-supported protected storage. Do not assume every UE or NF must have an HSM. | MC group/key management, KMS, server and UE storage | Exercise rekey under load, revoked-member exclusion, recovery, and KMS outage. |
| X2/S1/backhaul exposure and signaling abuse | Protect transport per trust boundary and security profile; authenticate peers, segment domains, apply telecom-aware filtering for GTP and SCTP signaling (EN-DC uses S1AP/X2AP, not NGAP), and deploy IDS/NDR. | RAN, X2, S1, backhaul, EPC boundaries | Review peer authentication, rules, captures/configuration, and detection tests. |
| Privileged management compromise | Isolate management networks; require PAM, MFA, least privilege, and audited time-bounded administration. | Hub, RAN, EPC, MC, KMS management | Test privileged-access workflows, session records, and emergency access review. |
| Uncorrelated incidents or unsafe automation | Correlate LTE, NR, EPC, MC, and Hub events in SIEM without exporting keys or plaintext subscriber content. Bound SOAR actions; require human approval for service-impacting changes. | Operator monitoring and response plane | Test event provenance, stale/missing telemetry alerts, playbook limits, and approvals. |
| Denial of service or loss of emergency priority | Apply overload/DDoS controls and policy-appropriate QoS, admission, and pre-emption for authorized MC service. QoS is not encryption; APN separation alone is not full isolation. Ordinary Internet service or VoLTE is not automatically MCX-assured. | RAN, transport, EPC, MC service edge | Measure congestion behavior and verify authorized priority without bypassing authorization. |

#### Availability and acceptance

Assess failures of the LTE anchor, NR leg, backhaul, EPC, MC server, identity/KMS, and Hub independently. Provide redundant services and diverse failure domains where feasible; EN-DC itself is not independent redundancy. Define and test latency, jitter, loss, and call-setup budgets under peak load and failover, including security overhead, group rekey, revoked-member exclusion, mobility, NR release, downgrade detection, and missing or stale telemetry.

Pre-approve narrowly scoped, time-limited degraded operation and audited break-glass procedures. Do not fail open to unrestricted new or elevated access, silently downgrade encryption, or tear down an ongoing critical call solely because the Hub is unreachable. Offline/direct mode or LMR interworking is available only when separately supported, engineered, and tested; it is not an automatic EN-DC feature.

#### Standards references for EN-DC and MC security

Use the edition applicable to the deployment; the linked editions are references, not a mandated profile or a claim of formal compliance.

- [3GPP TS 37.340, ETSI TS 137 340 V18.7.0 (Release 18)](https://www.etsi.org/deliver/etsi_ts/137300_137399/137340/18.07.00_60/ts_137340v180700p.pdf), especially clauses 4.1.2 and 4.3.2: dual-connectivity architecture and bearer-dependent user-plane paths.
- [3GPP TS 33.401, ETSI TS 133 401 V19.2.0 (Release 19)](https://www.etsi.org/deliver/etsi_ts/133400_133499/133401/19.02.00_60/ts_133401v190200p.pdf): EPS security, EN-DC security context, and user-plane integrity provisions.
- [3GPP TS 33.180, ETSI TS 133 180 V15.6.0 (Release 15)](https://www.etsi.org/deliver/etsi_ts/133100_133199/133180/15.06.00_60/ts_133180v150600p.pdf) ([3GPP specification record](https://portal.3gpp.org/desktopmodules/Specifications/SpecificationDetails.aspx?specificationId=3127)): security of mission-critical services. Verify mechanisms, endpoints, and edition for the deployed MC service.

### Architecture references and scope

For procedure and security detail, use the applicable releases of:

- **5GS:** 3GPP TS 23.501, 23.502, and 33.501.
- **EPC and policy control:** 3GPP TS 23.401, 23.203, and 33.401.
- **IMS:** 3GPP TS 23.228 and 33.203.

The Hub integrations above are proposal-specific and need deployment-specific threat modeling and assurance evidence.

## Zero-trust and adaptive security access

Every access request is evaluated using verified identity, device posture, requested resource, service purpose, and current risk. Grant only the minimum necessary scope and duration. Reassess access when posture, identity assurance, or threat context changes.

The Hub should fail securely for new or elevated access when required identity or policy checks cannot be completed. Existing mission-critical sessions must follow a pre-approved, narrowly scoped degraded-access mode when defined by policy.

### Zero Trust Network Access (ZTNA)

ZTNA helps protect against malicious actors abusing third-party applications by providing contractors and IT users isolated, least-privilege access to approved resources from anywhere through a client or policy-enforcing router. In a 5G Core environment, use it for Security Hub and telecom operations, management, and support paths—not as a replacement for 3GPP subscriber authentication, SBI protection, or user-plane security. Pair ZTNA with PKI, MFA, PAM, segmentation, least privilege, SIEM, and audit logging for administration and support.

## ZTA layout for 5G Core Network

**Access decision:** how a user and device are verified before the enforcement point grants a session.

```mermaid
flowchart TB
    accTitle: ZTA access decision
    User(["Operator / contractor"])
    Client["ZTNA client<br/>(managed device)"]
    Identity["Identity and device trust<br/>PKI • MFA • posture / attestation"]
    Hub["Security Hub<br/>Risk • posture • audit input"]
    PDP["Policy Decision Point<br/>(PDP)"]
    PEP["Policy Enforcement Point<br/>(PEP)<br/>ZTNA gateway / admin proxy"]

    User -->|"Admin / support request"| Client
    Client -->|"Verify identity<br/>and device"| Identity
    Identity -->|"Signed claims /<br/>posture"| PDP
    Hub -->|"Risk and audit<br/>context"| PDP
    PDP -->|"Scoped allow /<br/>deny decision"| PEP
    Client -->|"Protected<br/>management session"| PEP
```

**Management access and user data:** approved access reaches the core only through the management plane, on a separate path from user data. The whole 5G Core boundary runs on cloud / virtualization infrastructure.

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart TB
    accTitle: ZTA management access and the separate user-data path
    PEP["Policy Enforcement Point<br/>(PEP)<br/>ZTNA gateway / admin proxy"]

    subgraph Management["#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;Management plane"]
        PAM["PAM / bastion"]
        Ops["Operations consoles<br/>and admin APIs"]
    end

    subgraph RANBoundary["RAN trust boundary"]
        UE(["UE"])
        RAN["gNB"]
    end

    subgraph Core["5G Core trust boundary"]
        subgraph Managed["Managed functions"]
            ControlNFs["AMF • SMF • PCF"]
            IdentityNFs["AUSF • UDM / UDR<br/>• NRF"]
            NEF["NEF"]
        end
        UPF["UPF<br/>User-data path remains<br/>separate: ZTA / ZTNA<br/>is not inline here."]
    end

    DN(("Data<br/>network"))

    PEP -->|"Enforce approved access"| PAM
    PAM -->|"Privileged operations"| Ops
    Ops -.->|"Management<br/>interfaces"| Managed
    UE -->|"Radio access"| RAN
    RAN -->|"User-plane traffic"| UPF
    UPF -->|"User data"| DN
```

ZTA, with ZTNA as an access implementation, governs administrative and support access to 5G Core resources using identity, device trust, risk, and least-privilege policy. It complements—but does not replace—3GPP subscriber authentication or user-plane protections, and must not be inserted inline on user-data paths.

## Cyberphysical security for AI/ML-enabled telecom

Cyberphysical security protects the combined digital and physical system: sensing, computation, communication, and control that affect real-world network equipment and services. In this proposal, that includes AI-supported operational workflows, automated control loops, and fielded infrastructure.

### What is needed

- **Governance and accountability:** maintain an inventory of cyberphysical assets, owners, dependencies, safety and service criticality, and approved operating limits. Define who may approve, deploy, and override automated actions.
- **Secure architecture and boundaries:** map control, management, user, and safety-relevant paths across UE, RAN, core, edge/cloud, and supplier systems. Segment these domains, minimize exposed interfaces, and constrain administrative reach.
- **Identity and trust:** use unique, lifecycle-managed identities for devices, network functions, workloads, models, agents, and operators. Authenticate and authorize every interaction with least privilege.
- **Telemetry and observability:** correlate authorized network, system, radio, physical-condition, model, and agent-action telemetry with reliable time and asset context. Protect logs against tampering and preserve chain of custody.
- **Safety, resilience, and response:** define safe operating envelopes, human oversight and emergency stop/override paths, bounded actions, and pre-approved fallback behavior. Prepare coordinated cyber and physical incident response.

### Main challenges

- **AI/ML Ops and autonomy:** models can drift, be poisoned, or behave unexpectedly under changing conditions. Automated pipelines and agents increase the speed, scale, and reach of changes, while opaque decisions reduce explainability.
- **Mixed vendors and legacy systems:** equipment, interfaces, update practices, assurance evidence, and telemetry vary across suppliers and generations. Some fielded devices have limited cryptographic capability or weak remote management controls.
- **Physical-layer dependencies:** radio propagation, spectrum conditions, antennas, synchronization, power, backhaul, and site access affect service behavior. Physical faults and environmental changes can look like cyber issues, and vice versa.
- **Mission-critical consequences:** outages or unsafe changes can affect emergency communications and public safety. Availability and rapid recovery must be balanced with authentication, containment, and evidence preservation.
- **Operational complexity:** distributed edge sites, shared infrastructure, real-time constraints, data quality, and dependence on identity, time, telemetry, and model services complicate consistent control.

### Framework design

Use layered controls and defense in depth from physical sites and radio access through transport, core, edge/cloud, AI/ML pipelines, management, and operations. Apply zero trust to users, devices, workloads, models, agents, and vendors.

Constrain automation with narrowly scoped, time-limited permissions, action allowlists and rate limits, policy checks, independent safety constraints, and human approval for high-impact changes. Separate training, validation, deployment, and operational control.

Continuously monitor system and physical-layer indicators, compare observed behavior with approved baselines and safety limits, and investigate anomalies using correlated evidence. Prepare tested safe-mode and recovery procedures for critical services.

### High-level attack and failure categories

The following categories support threat modeling and defensive planning; they are not an exhaustive list or operational instructions.

| Category | Examples and potential effects |
| --- | --- |
| Radio and physical-layer interference | Jamming or harmful interference, spoofed or manipulated signals, positioning/timing deception, and exploitation of weak or misconfigured radio parameters can affect availability and trust. |
| Physical infrastructure and environment | Unauthorized site or equipment access, tampering with antennas/cabling, power or cooling disruption, environmental damage, and compromise of exposed edge equipment can create outage or safety impact. |
| RAN, transport, and control signaling | Malformed or abusive signaling, protocol or configuration weaknesses, routing/backhaul disruption, and manipulation of control-plane information can cause service degradation or unauthorized access. |
| Sensors, telemetry, and data integrity | Forged, replayed, missing, delayed, or biased measurements and logs can conceal faults, trigger incorrect controls, or contaminate operational and training data. |
| AI/ML pipeline and model | Training-data poisoning, model tampering or substitution, adversarial inputs, extraction or leakage, drift, and compromised dependencies can produce unsafe or misleading decisions. |
| Agents, APIs, and automation | Compromised agent identities, excessive tool permissions, prompt or context manipulation, unauthorized API actions, and unsafe feedback loops can turn a limited compromise into broader control loss. |
| Identity, software, and supply chain | Stolen credentials, weak key lifecycle, compromised updates or build systems, counterfeit or altered components, and unverified model/software provenance can undermine trust across the stack. |
| Availability, safety, and recovery | Denial of service, cascading failures, resource exhaustion, destructive changes, and attacks on backup, failover, or recovery dependencies can interrupt mission-critical services. |

## TCC and mission-critical operation or communications

For TCC deployments and other mission-critical services, include the operational threat model, service criticality, users, and safety constraints in policy and risk decisions. Preserve availability through layered detection, graceful degradation, fail-safe defaults, and tested recovery.

Prioritize essential communications under congestion, isolate faults and compromised components, and maintain a secure fallback mode with explicit limits and expiry. Test loss of connectivity to critical dependencies and verify emergency procedures.

## Standards and assurance crosswalk

| Framework | Design application | Assurance evidence |
| --- | --- | --- |
| 3GPP, especially TS 33.501 | Use the 5G system security architecture and procedures as the baseline for subscriber authentication, key handling, and protection of 5G interfaces. | Architecture and implementation mapping, test results, conformance evidence. |
| GSMA, including NESAS and the GSMA 5G security guidance | Apply network-equipment lifecycle assurance and telecom-specific security guidance to procurement, supplier evaluation, and operation. | Supplier assurance records, vulnerability handling process, control validation. |
| ETSI | Apply relevant telecom and NFV security specifications to virtualized network functions, cloud infrastructure, and management interfaces. | Hardening baselines, isolation tests, vulnerability scan reports. |
| NIST CSF 2.0, SP 800-207, and applicable SP 800-53 controls | Organize governance and risk outcomes, implement zero-trust access decisions, and select/test technical and operational controls. | Control register, risk treatment plan, identity and logging evidence. |
| ISO/IEC 27001:2022 | Operate the framework within a scoped information security management system, including risk treatment and continual improvement. | Defined ISMS scope, risk-treatment records, audit artifacts, corrective actions. |

This is a practical mapping, not a statement that the frameworks are interchangeable. Maintain a deployment-specific control register with the exact standard edition and clause/control, implementation status, and evidence.

## Validation and lifecycle management

Before deployment, threat-model each service and trust boundary; verify __cryptographic identity__ and authorization paths; test segmentation and micro-segmentation (traditional network segmentation combined with fine-grained workload separation) and failover; and confirm that monitoring, incident response, and recovery are exercised regularly.

## 5G control- and user-plane vulnerability review

This section consolidates the attached survey, *Investigating Security Vulnerabilities in 5G Control and User Planes: Attack Patterns and Protection Strategies*, as an additional threat-modeling reference.

### Scope, contribution, and analytical position

The paper is a vulnerability-prioritized survey of 5G Standalone (SA) control-plane, user-plane, and cross-plane weaknesses. Its contribution is to map reported threats to 5G network functions and interfaces rather than to propose a single defense architecture.

### Review protocol and architecture map

The authors describe a PRISMA-aligned literature review covering 2020–2025. They searched IEEE Xplore, ACM Digital Library, SpringerLink, Google Scholar, NVD/CVE records, GSMA material, 3GPP security documents, and related sources.

The paper classifies exposure by the primary affected domain:

- **Control plane:** UE/gNB signaling and N1/N2, AMF/SMF/AUSF/UDM/PCF, service-based interfaces (SBI), and SMF–UPF session control over N4/PFCP.
- **User plane:** UPF forwarding, GTP-U tunnels such as N3/N9, and traffic crossing slice boundaries.
- **Cross-plane and shared infrastructure:** slice isolation, shared-resource contention and side channels, common data repositories, virtualization/orchestration, and radio/spectrum conditions that affect both planes.

The following diagrams separate the concern areas so they remain easy to read in GitHub’s renderer.

#### Diagram 5. 5G reference architecture with representative attack boundaries

**Reference architecture:** the functions and the interfaces between them.

```mermaid
flowchart TB
    accTitle: Diagram 5a. 5G reference architecture
    UE["UE"]
    RAN["RAN / NG-RAN"]
    AMF["AMF"]
    SMF["SMF"]
    UPF["UPF"]
    DN["Data network"]
    UDR["UDR"]

    UE <-->|"Uu / radio"| RAN
    UE -.->|"N1 / NAS"| AMF
    RAN <-->|"N2 / NGAP"| AMF
    RAN <-->|"N3 / GTP-U"| UPF
    AMF <-->|"N11"| SMF
    AMF <-->|"SBI / data"| UDR
    SMF <-->|"SBI / data"| UDR
    SMF <-->|"N4 / PFCP"| UPF
    UPF <-->|"N6"| DN
```

**Attack boundaries:** dotted arrows show where each threat applies, including the CNF runtime dependencies of AMF and UPF.

```mermaid
flowchart LR
    accTitle: Diagram 5b. Representative attack boundaries
    RAN["RAN / NG-RAN"]
    AMF["AMF"]
    SMF["SMF"]
    UPF["UPF"]
    UDR["UDR"]
    CNF["CNF runtime"]

    RuntimeThreat["Runtime / supply chain"] -.-> CNF
    CNF -.->|"isolation /<br/>supply chain"| AMF
    CNF -.->|"isolation /<br/>supply chain"| UPF
    RadioThreat["Radio / jamming"] -.-> RAN
    SliceThreat["Slice / contention"] -.-> RAN
    SliceThreat -.-> UPF
    SignalThreat["Signaling / floods"] -.-> AMF
    PFCPThreat["PFCP abuse"] -.-> SMF
    APIThreat["API / exposure"] -.-> UDR
    UserThreat["User-plane attack"] -.-> UPF
```

This diagram keeps each boundary distinct:

- radio and NG-RAN
- control-plane signaling
- user-plane forwarding
- cloud-native/runtime dependencies
- slice-sharing effects

### Vulnerability classes and defensive priorities

| Area | Vulnerability patterns highlighted in the survey | Security Hub and operator focus |
| --- | --- | --- |
| Container and orchestration security | Untrusted or altered images, supply-chain compromise, excessive container privileges, runtime escapes, and exposed orchestration credentials can break workload isolation. | Enforce signed images, admission controls, least privilege, runtime detection, and secret protection. |
| Control-plane denial of service | NGAP signaling floods and registration/paging storms can consume AMF/UDM capacity; signaling may be costly to process even when rejected. | Apply signaling validation, rate limiting, prioritization, and capacity protection. |
| User-plane denial of service and visibility | GTP-U echo amplification can turn a compromised network element into a traffic amplifier; limited internal user-plane visibility can delay detection of attacks. | Monitor user-plane behavior, detect anomalies, and limit amplification paths. |
| PFCP / N4 | Association flooding or weak peer/node validation can exhaust SMF state or enable unauthorized association and forwarding-rule changes, bridging control decisions to user-plane impact. | Authenticate peers, validate state transitions, and protect PFCP sessions. |
| MitM and access paths | The survey discusses constrained exposure during initial registration before security activation, radio-access impersonation scenarios, and compromised untrusted non-3GPP access. | Use strong authentication, protected transport, and boundary controls. |
| Synchronization, jamming, and spoofing | SSB interference/jamming can disrupt synchronization and availability; spoofed or manipulated signals and physical tampering can mislead devices or impair access. | Combine radio monitoring, physical protection, and fallback procedures. |
| Spectrum slicing and isolation | Unauthorized spectrum use or inter-slice interference can degrade slice QoS; logical slices sharing RAN, backhaul, or compute may leak information through contention. | Enforce isolation, monitor contention, and validate slice policy. |
| Control-plane APIs and identity | Weak SBI/API authorization or input handling can expose NF services and common data. Control-plane identifier exposure (for example, IMEI/PEI or 5G-GUTI) can enable tracking or correlation. | Harden APIs, minimize identity exposure, and centralize authorization. |
| AKA and software-defined networking | The paper discusses literature claims about replay/session-confusion or integrity assumptions in AKA and notes software-defined control as an expanded programmability risk. | Validate implementations, monitor control logic, and protect trusted inputs. |

The mapping is useful for Security Hub telemetry and risk correlation: associate an alert with its NF, interface, plane, slice, asset owner, and evidence confidence. Keep enforcement at the relevant control point rather than inserting the Hub into data paths.

### Criticality scoring and risk prioritization

The paper describes a semi-quantitative score combining exploit probability, impact, real-world likelihood, and CVSS-derived severity, with inputs normalized to a 0–1 scale. Its narrative formula is useful as a prioritization aid, but it should be adapted to local architecture and mission context.

The survey’s overall prioritization is still useful qualitatively:

1. **Urgent assessment:** control-plane signaling/registration floods and container-runtime or orchestration compromise, because they can affect core availability or cross NF isolation.
2. **High-impact follow-up:** PFCP association abuse, GTP-U amplification and user-plane interception, access-path MitM, AKA implementation assumptions, and inter-slice interference/isolation.
3. **Context-dependent monitoring:** SSB jamming/spoofing and control-plane identifier exposure, whose impact depends on radio conditions, exposure, and service context.

Operators should independently score each threat using local exposure, exploit evidence, service/safety impact, existing controls, and recovery capability. Priorities must reflect actual architecture, not only literature frequency.

### Mitigation synthesis and implications for the Security Hub

The paper’s mitigation taxonomy spans identity/data protection, secure architecture, continuous monitoring and threat intelligence, personnel awareness, governance and collaboration, supply-chain controls, and post-incident learning.

- Give first attention to NF signaling overload protections, container/runtime isolation and provenance, authenticated N4/PFCP peers, and user-plane DDoS visibility.
- Harden SBI and exposed APIs with NF identity, least-privilege authorization, input validation, rate limits, and auditable policy changes; protect subscriber data and identifiers through minimization and logging controls.
- Continuously correlate control-plane events, UPF telemetry, slice/resource behavior, software inventory, and infrastructure findings, while preserving privacy and separating operational control from monitoring outputs.
- Test mitigations for performance and availability effects—including processing, latency, resource use, and guard-band costs—and define safe fallback behavior for mission-critical services.
- Track each finding to a specific asset/interface, evidence source, control owner, remediation, and retest. Distinguish a standards gap from a deployment/configuration gap; standards coverage does not eliminate the need for implementation assurance.

The survey concludes that control-plane signaling and virtualized infrastructure dominate its immediate concern, while user-plane monitoring and practical slice isolation remain under-addressed. It identifies a need for more work on AI/ML-assisted detection, dynamic adaptation, and broader validation under realistic network conditions.

## References

This design considers:

- **International standards:** 3GPP, GSMA, ETSI, NIST, and ISO/IEC 27001.
- **Best practices:** defense in depth, zero trust architecture, adaptive security mechanisms, cryptographic signatures, trusted boundaries, and hardening of network elements, for example with a Minimum Baseline Security Standard (MBSS) for telecom configuration.
- **Organizational security policies** of the operator.

Further reading:

- https://www.itbrew.com/topic/cybersecurity

## Disclaimer
*All opinions are my own. Some content was generated with AI assistance.*
  

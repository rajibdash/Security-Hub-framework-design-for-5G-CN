# Security Hub framework design for 5G core networks (draft) 

This repository proposes a Network Security Hub for assessing and clearing devices before they access a 5G core network. Device cryptographic identification is one input to access decisions. 
It does not replace baseline subscriber authentication, authorization, or ongoing security monitoring as in legacy.

## Security objectives

The design targets alignment with 3GPP, GSMA, ETSI, NIST, and ISO/IEC 27001 security requirements. It applies defense in depth across the device, access network, 5G core, cloud/virtualization, management, and recovery boundaries.

## Security Hub framework design for 5G CN

Investigation, research and proposal for Network Security Hub for security check and clearance via Cryptographic signature identification of device before access.

## Current Best Thinking

To design end-to-end security architectures for public safety, mission-critical communications and telecom infrastructures (covering 4G/LTE, 5G, RAN, EPC/5GC, IMS, OSS/BSS, 
and NTN/Non-Terrestrial Networks). The same security infrastructure will be scalable and extended for __6G security__ as it is targetting AI based network operation in all cluster 
deployments in near future. AI based access or operation is increasing more attacking surfaces across all domains of existing network services and applications, so strong security 
policies needed based on changes network states and AI Agents behaviour even if using hybrid models with vendor specific/operator informations as authorization. 
Apart from that AI Security and safety is also maintained via SLM/LLMs. Also, Cyberphysical security is important as well, as agents and their operations are integrated in physical layer
in AI-Native RAN perspective. A proper guidance with solid step forward for stronger security is needed to deploy for public safety as on-device AI Agents can be rogue at any point of time 
in network operations/communications.

## Layered architecture and controls

| Layer | Security controls |
| --- | --- |
| Device and identity | Verify device credentials and cryptographic signatures, certificate validity and revocation, secure boot/attestation where supported, and software/inventory status. Bind identity to asset ownership and revocation workflows. |
| Access and transport | Apply 5G authentication and key-management procedures, mutual authentication where supported, protected signaling/user-plane transport, segmentation, and rate limits. Do not trust transport alone. |
| 5G core and services | Enforce least-privilege authorization between network functions, secure service-based interfaces, validate API inputs, protect credentials and keys, and isolate tenants and workloads. |
| Cloud, virtualization, and supply chain | Harden hosts and containers, restrict administrative interfaces, separate management and workload planes, maintain signed and traceable software artifacts, and verify provenance of images and models. |
| Security Hub and operations | Centralize policy decisions and auditable security events; protect the Hub as a critical control plane; use role separation, strong administrator authentication, tamper-evident logging, and safe fallback behavior. |
| Governance and recovery | Maintain risk assessments, asset ownership, incident response and recovery plans, access reviews, evidence of control operation, and continual improvement. Apply information-security controls to changes and exceptions. |

## Core network architectures and flows

The diagrams below cover the main functions and end-to-end paths for **non-roaming 5G standalone (SA)** and **4G/LTE Evolved Packet Core (EPC)** access.

These are logical reference architectures, not deployment inventories or exhaustive maps of every optional 3GPP interface. Functions may be distributed or combined; roaming, interworking, non-3GPP access, and vendor-specific topologies can alter the exact realization.

**How to read the diagrams**

- **Solid links:** standardized connectivity, labeled with the interface and its purpose.
- **Dotted links:** logical signaling or the proposed Security Hub integration, as labeled.
- **Arrows:** interaction paths, not a message sequence. User traffic is bidirectional.
- **Short node labels:** function acronyms and roles; full names appear below each view.

The 5G architecture is split into two complementary views to keep the access/session path separate from supporting services. Neither view places the Security Hub in the user-data path.

### 5G SA Core network

#### Diagram 1. Access, sessions, policy, and user traffic

```mermaid
flowchart LR
    subgraph Access5G["Device and NG-RAN"]
        UE5["UE\nDevice"]
        gNB["gNB\n5G base station"]
    end

    subgraph Control5G["5GC control plane"]
        AMF["AMF\nAccess and mobility"]
        SMF["SMF\nSessions"]
        PCF["PCF\nPolicy"]
    end

    subgraph User5G["User plane and services"]
        UPF["UPF\nPacket forwarding"]
        DN5["DN\nInternet / enterprise / IMS"]
    end

    Hub5["Proposed Security Hub\nPosture / risk / audit"]

    UE5 <-->|"Uu: radio"| gNB
    UE5 -.->|"N1: NAS via gNB"| AMF
    gNB <-->|"N2: access signaling"| AMF
    gNB <-->|"N3: GTP-U data"| UPF
    AMF <-->|"N11: session setup"| SMF
    AMF <-->|"N15: access policy"| PCF
    SMF <-->|"N7: session policy"| PCF
    SMF <-->|"N4: PFCP rules"| UPF
    UPF <-->|"N6: data"| DN5
    Hub5 -.->|"Proposed policy input"| PCF
```

*5G SA access/session view: AMF coordinates access, SMF manages sessions, and UPF forwards user traffic.*

- **Registration:** UE → gNB → AMF; N1 is a logical UE–AMF association carried over the radio and N2 path, not a direct physical connection.
- **Session and policy:** AMF → SMF; PCF supplies access/session policy, and SMF installs UPF rules.
- **User traffic:** UE ↔ gNB ↔ UPF ↔ DN. AMF, SMF, and the service-based interfaces (SBI) do not forward user payload.
- **Hub integration:** the dotted policy input is operator-defined, **not a standardized 3GPP interface**.

**Function names:** UE — User Equipment; AMF — Access and Mobility Management Function; SMF — Session Management Function; PCF — Policy Control Function; UPF — User Plane Function; DN — Data Network.

#### Diagram 2. Authentication, discovery, and supporting services

```mermaid
flowchart LR
    subgraph Consumers5G["Core functions from the access/session view"]
        AMFs["AMF"]
        SMFs["SMF"]
        PCFs["PCF"]
    end

    subgraph Identity5G["Authentication and subscriber data"]
        AUSF["AUSF\nAuthentication"]
        UDM["UDM\nSubscriber data"]
        UDR["UDR\nData repository"]
    end

    subgraph Support5G["Discovery, slicing, and charging"]
        NRF["NRF\nNF discovery"]
        NSSF["NSSF\nSlice selection"]
        CHF["CHF\nCharging"]
    end

    subgraph Exposure5G["Application exposure"]
        AF5["AF\nApplication"]
        NEF["NEF\nControlled exposure"]
    end

    AMFs <-->|"N12: authentication"| AUSF
    AUSF <-->|"N13: auth support"| UDM
    UDM <-->|"N35: data access"| UDR
    AMFs <-->|"N8: subscription"| UDM
    SMFs <-->|"N10: session data"| UDM
    PCFs <-->|"N36: policy data"| UDR
    NEF <-->|"N37: data access"| UDR
    AMFs <-->|"N22: slice selection"| NSSF
    AMFs <-->|"Nnrf: discovery"| NRF
    SMFs <-->|"Nchf: charging"| CHF
    AF5 <-->|"N5: trusted AF policy"| PCFs
    AF5 <-->|"Authorized exposure"| NEF
```

*5G SA supporting-services view: authentication, subscriber data, slice selection, discovery, charging, and application exposure.*

- **Authentication:** AMF → AUSF → UDM; device posture supplements subscriber authentication.
- **Discovery:** the AMF–NRF link is representative; NFs register and discover authorized services through NRF.
- **Applications:** trusted AFs can use N5; external/untrusted AF access is mediated by NEF with authorization and filtering.

**Function names:** AUSF — Authentication Server Function; UDM — Unified Data Management; UDR — Unified Data Repository; NRF — Network Repository Function; NSSF — Network Slice Selection Function; CHF — Charging Function; AF — Application Function; NEF — Network Exposure Function.

**SBI routing:** NF consumers invoke producer services directly or indirectly through an optional Service Communication Proxy (SCP), according to the deployment model. There is no extra network function inserted in the user-plane path.

Producer API names are **Namf, Nsmf, Nnssf, Nnrf, Nausf, Nudm, Npcf, Nudr, Nnef, and Nchf**. Reference-point labels in the diagrams identify key NF relationships; the flow details below pair them with the corresponding procedures.

##### 5G SA diagram scope note

The SA diagrams above are **intentionally simplified** for readability. They show the primary access, session, policy, subscriber-data, discovery, charging, and exposure functions, but they are **not exhaustive**.

The following 5GC network elements are not shown in the first two diagrams because they were omitted for visual clarity or because they are supporting functions that can be added in expanded views:

- **SMSF** — Session Management Function support for SMS-based services
- **5G-EIR-BE** — 5G Equipment Identity Register back-end
- **5G-EIR-FE** — 5G Equipment Identity Register front-end

These functions are valid parts of the 5G core ecosystem and may be relevant in deployments, but they were kept out of the main access/session diagrams to avoid overcrowding.

#### Diagram 3. Expanded 5G core supporting-services view including omitted functions

```mermaid
flowchart LR
    subgraph AccessSupport["5G core support functions"]
        AMF["AMF\nAccess and mobility"]
        SMF["SMF\nSessions"]
        SMSF["SMSF\nSMS session support"]
        AUSF["AUSF\nAuthentication"]
        UDM["UDM\nSubscriber data"]
        UDR["UDR\nData repository"]
        NRF["NRF\nNF discovery"]
        NEF["NEF\nControlled exposure"]
        NSSF["NSSF\nSlice selection"]
        PCF["PCF\nPolicy"]
        CHF["CHF\nCharging"]
        EIRBE["5G-EIR-BE\nBackend"]
        EIRFE["5G-EIR-FE\nFrontend"]
    end

    AMF <-->|"N12"| AUSF
    AUSF <-->|"N13"| UDM
    UDM <-->|"N35"| UDR
    AMF <-->|"N8"| UDM
    SMF <-->|"N10"| UDM
    AMF <-->|"N22"| NSSF
    AMF <-->|"Nnrf"| NRF
    SMF <-->|"Nchf"| CHF
    PCF <-->|"N36"| UDR
    NEF <-->|"N37"| UDR
    AF5["AF\nApplication"] <-->|"N5"| PCF
    SMSF <-->|"SMS policy / procedures"| AMF
    EIRFE <-->|"equipment identity query"| EIRBE
    EIRFE <-->|"policy / screening"| AMF
```

*Expanded supporting-services view: this adds SMSF and 5G-EIR front-end/back-end functions without changing the main access/session view.*

##### Why these functions were not in the first diagram

- **SMSF** is an auxiliary service-support function rather than a primary access/session controller.
- **5G-EIR-BE / 5G-EIR-FE** are specialized equipment-identity functions and would have made the main SA diagram too dense.
- The README keeps the first SA diagram focused on the most common access/session path and uses the supporting-services diagram for identity, discovery, policy, and exposure functions.

#### 5G SA flow details

##### Discovery and slice selection

NFs register profiles and service availability with the NRF and discover authorized producers using **Nnrf**. The AMF consults the NSSF using **N22 / Nnssf** for slice selection; subscription, availability, and policy context guide the choice.

##### Registration and authentication

UE sends a NAS Registration Request over **N1**, relayed by the gNB over **N2 (NGAP / SCTP)**. The AMF coordinates identity, authentication, NAS security, subscription checks, and registration acceptance.

AMF invokes AUSF over **N12 / Nausf**; AUSF uses UDM over **N13 / Nudm** for authentication support. UDM's authentication credential processing function (ARPF) handles home-network credentials.

**5G-AKA or EAP-AKA'**, as applicable, establishes authenticated access and key material. NAS and access-stratum security are activated in their respective procedures. Device posture does not replace subscriber authentication.

##### PDU session establishment

UE requests a PDU session through AMF; AMF invokes SMF over **N11 / Nsmf**. SMF obtains session subscription data through **N10 / Nudm**, selects a UPF, and establishes **N4 / PFCP** rules.

N1/N2 session signaling configures UE and gNB resources and N3 tunnel information before user traffic is forwarded.

##### Policy, application influence, and charging

- **Access and session policy:** AMF obtains access/mobility policy over **N15 / Npcf**; SMF obtains session policy over **N7 / Npcf**.
- **Repository access:** PCF uses **N36 / Nudr**, UDM uses **N35 / Nudr**, and NEF can use **N37 / Nudr** for authorized repository access.
- **Application influence:** a trusted AF can use **N5** toward PCF; external/untrusted AF access is mediated by NEF with authorization and filtering.
- **Charging:** SMF exchanges charging requests and usage information with CHF over **Nchf**. UPF usage reporting reaches SMF over N4; charging can affect session handling according to operator policy.

##### User-plane forwarding and lifecycle

**UE ↔ gNB ↔ UPF ↔ DN** uses Uu, **N3 / GTP-U**, and **N6**. SMF programs packet detection, forwarding, QoS enforcement, and usage reporting in UPF over N4; multiple UPFs may add **N9 / GTP-U** for inter-UPF forwarding in supported designs.

Mobility updates tunnels, and session release removes the associated resources and forwarding state. AMF, SMF, and the SBI are not in the user-data path.

#### Diagram 4. Security Hub observation and enforcement in 5G

```mermaid
flowchart LR
    Hub5["Security Hub"]
    PCF["PCF"]
    SMF["SMF"]
    UPF["UPF"]
    Telemetry["Telemetry / audit / posture"]
    Controls["Policy and admission controls"]

    Telemetry -.-> Hub5
    Hub5 -.-> Controls
    Controls -.-> PCF
    Controls -.-> SMF
    Controls -.-> UPF
```

- **Observe:** collect authorized NF/API security events, device-attestation results where supported, and user-plane anomaly/usage telemetry through operator-defined management and analytics integrations.
- **Enforce:** feed risk decisions into policy and admission controls through supported integration points. PCF/SMF and UPF remain responsible for standard policy/session enforcement.
- **Protect interfaces:** protect SBI with authenticated, authorized service access, TLS and applicable OAuth 2.0 controls. Protect N2/N3/N4 transport according to trust boundaries, restrict exposure, and log policy decisions.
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

#### Diagram 5. Attach, bearers, IMS, and user traffic

```mermaid
flowchart LR
    subgraph Access4G["Device and E-UTRAN"]
        UE4["UE\nDevice"]
        eNB["eNodeB\nLTE base station"]
    end

    subgraph Control4G["EPC control and policy"]
        MME["MME\nMobility and attach"]
        HSS["HSS\nSubscriber and auth data"]
        PCRF["PCRF\nPolicy and charging"]
    end

    subgraph Gateways4G["EPC gateways"]
        SGW["SGW\nServing gateway"]
        PGW["PGW\nPDN gateway / PCEF"]
    end

    subgraph Services4G["External networks and services"]
        DN4["PDN\nInternet / enterprise"]
        IMS["IMS\nIncludes P-CSCF"]
    end

    Hub4["Proposed Security Hub\nPosture / risk / audit"]

    UE4 <-->|"LTE-Uu: radio"| eNB
    UE4 -.->|"NAS: via eNodeB"| MME
    eNB <-->|"S1-MME: attach signaling"| MME
    MME <-->|"S6a: authentication"| HSS
    MME <-->|"S11: bearer control"| SGW
    eNB <-->|"S1-U: GTP-U data"| SGW
    SGW <-->|"S5: control + data"| PGW
    PCRF <-->|"Gx: policy rules"| PGW
    PGW <-->|"SGi: IP data"| DN4
    PGW <-->|"SGi: IMS connectivity"| IMS
    IMS <-->|"Rx: media policy"| PCRF
    IMS <-->|"Cx: subscriber services"| HSS
    Hub4 -.->|"Proposed policy input"| PCRF
```

*4G/EPC view: MME handles attach, SGW/PGW provide packet connectivity, and PCRF supplies bearer policy. IMS is an optional service branch.*

- **Attach and authentication:** UE → eNodeB → MME; MME obtains authentication and subscription data from HSS.
- **Bearers and policy:** MME controls bearer setup through SGW/PGW; PCRF supplies rules to PGW.
- **User traffic:** UE ↔ eNodeB ↔ SGW ↔ PGW ↔ external PDN or IMS. MME, HSS, and PCRF do not forward user payload.
- **IMS:** Rx carries P-CSCF media-policy requirements; Cx connects I-CSCF/S-CSCF subscriber services to HSS.
- **Hub integration:** the dotted policy input is operator-defined, **not a standardized 3GPP interface**.

**Function names:** MME — Mobility Management Entity; HSS — Home Subscriber Server; SGW — Serving Gateway; PGW — PDN Gateway; PDN — Packet Data Network; PCRF — Policy and Charging Rules Function; IMS — IP Multimedia Subsystem; P-CSCF — Proxy Call Session Control Function.

This shows the **GTP-based EPC option with integrated gateway control/user-plane functions**. S5 connects SGW and PGW within a PLMN; **S8** is the corresponding inter-PLMN reference point for applicable roaming deployments.

IMS is an optional service domain reached through packet connectivity, not a mandatory hop for Internet traffic. Its internal CSCF/media architecture is abbreviated.

#### EPC flow details

##### EPS attach and authentication

UE sends a NAS Attach Request via eNodeB and **S1-MME (S1AP / SCTP)** to MME. MME coordinates identity, security, and location registration with HSS over **S6a / Diameter**; subscription and APN authorization are checked before connectivity is granted.

MME retrieves authentication vectors from HSS over S6a and conducts **EPS-AKA** with UE. The resulting key hierarchy supports NAS security between UE/MME and access-stratum security between UE/eNodeB.

The Hub's posture checks supplement, but do not replace, subscriber authentication.

##### PDN connection and default bearer

Typically alongside initial attach, MME selects SGW/PGW and sends a Create Session request over **S11 / GTPv2-C**; SGW forwards it over **S5 / GTPv2-C** to PGW. PGW allocates the UE's PDN address and default bearer parameters.

MME/eNodeB establish the radio and S1 bearer resources, and S11 bearer updates convey tunnel endpoints. Attach Accept/default EPS bearer activation completes connectivity.

##### Policy and dedicated bearers

PCRF supplies policy and charging-control rules over **Gx / Diameter** to the PCEF in PGW. When authorized QoS needs a dedicated bearer, PGW initiates bearer creation along this control path:

**PGW → S5 → SGW → S11 → MME → S1-MME → eNodeB**, with NAS bearer signaling to UE.

##### IMS voice and multimedia

UE obtains IMS PDN connectivity, then performs SIP registration through P-CSCF toward the IMS core. IMS authentication/subscriber services use **Cx** between I-CSCF/S-CSCF and HSS, distinct from EPS attach.

P-CSCF supplies media-session requirements over **Rx / Diameter** to PCRF; Gx rules can trigger dedicated bearers for VoLTE media. SIP and media use packet bearers, not MME's signaling path.

##### User-plane forwarding and lifecycle

**UE ↔ eNodeB ↔ SGW ↔ PGW ↔ external PDN/IMS** uses LTE-Uu, **S1-U / GTP-U**, **S5 / GTP-U**, and **SGi / IP**. SGW anchors access mobility; PGW provides PDN connectivity and policy enforcement. MME, HSS, and PCRF do not forward user payload.

Handover/path-switch procedures update tunnels, and detach/PDN disconnection releases bearers and gateway state.

#### Security Hub observation and enforcement in EPC

- **Observe:** correlate authorized MME/HSS authentication events, Diameter and GTP signaling anomalies, gateway telemetry, and IMS events.
- **Enforce:** apply risk decisions through operator-supported admission and PCRF/PCEF policy integrations. Do not insert the Hub as an undocumented S1/S6a/Gx intermediary.
- **Protect interfaces:** filter and rate-limit Diameter/GTP at trust boundaries, secure transport and administrative access, segment control/user/IMS domains, and protect subscriber identifiers and keys.
- **Protect applications:** LTE radio user-plane protection is not equivalent to end-to-end application protection; apply appropriate transport/application security beyond the radio link.

### Architecture references and scope

For procedure and security detail, use the applicable releases of:

- **5GS:** 3GPP TS 23.501, 23.502, and 33.501.
- **EPC and policy control:** 3GPP TS 23.401, 23.203, and 33.401.
- **IMS:** 3GPP TS 23.228 and 33.203.

The Hub integrations above are proposal-specific and need deployment-specific threat modeling and assurance evidence.

## Zero-trust and adaptive security access

Every access request is evaluated using verified identity, device posture, requested resource, service purpose, and current risk. Grant only the minimum necessary scope and duration. Reassess access when conditions change.

The Hub should fail securely for new or elevated access when required identity or policy checks cannot be completed. Existing mission-critical sessions must follow a pre-approved, narrowly scoped degraded mode when appropriate.

## Cyberphysical security for AI/ML-enabled telecom

Cyberphysical security protects the combined digital and physical system: sensing, computation, communication, and control that affect real-world network equipment and services. In this proposal, that includes AI/ML pipelines, automation agents, radio infrastructure, edge/cloud systems, and operational controls.

### What is needed

- **Governance and accountability:** maintain an inventory of cyberphysical assets, owners, dependencies, safety and service criticality, and approved operating limits. Define who may approve, deploy, suspend, or override automation.
- **Secure architecture and boundaries:** map control, management, user, and safety-relevant paths across UE, RAN, core, edge/cloud, and supplier systems. Segment these domains, minimize exposed interfaces, and constrain trust relationships.
- **Identity and trust:** use unique, lifecycle-managed identities for devices, network functions, workloads, models, agents, and operators. Authenticate and authorize every interaction with least privilege.
- **Telemetry and observability:** correlate authorized network, system, radio, physical-condition, model, and agent-action telemetry with reliable time and asset context. Protect logs against tampering and loss.
- **Safety, resilience, and response:** define safe operating envelopes, human oversight and emergency stop/override paths, bounded actions, and pre-approved fallback behavior. Prepare coordinated cyber-physical incident response.

### Main challenges

- **AI/ML Ops and autonomy:** models can drift, be poisoned, or behave unexpectedly under changing conditions. Automated pipelines and agents increase the speed, scale, and reach of changes, while opaque decisions can slow investigation.
- **Mixed vendors and legacy systems:** equipment, interfaces, update practices, assurance evidence, and telemetry vary across suppliers and generations. Some fielded devices have limited cryptographic capability or patchability.
- **Physical-layer dependencies:** radio propagation, spectrum conditions, antennas, synchronization, power, backhaul, and site access affect service behavior. Physical faults and environmental changes can look like cyber incidents and vice versa.
- **Mission-critical consequences:** outages or unsafe changes can affect emergency communications and public safety. Availability and rapid recovery must be balanced with authentication, containment, and control.
- **Operational complexity:** distributed edge sites, shared infrastructure, real-time constraints, data quality, and dependence on identity, time, telemetry, and model services complicate consistent policy enforcement.

### Framework design

Use layered controls and defense in depth from physical sites and radio access through transport, core, edge/cloud, AI/ML pipelines, management, and operations. Apply zero trust to users, devices, workloads, models, and automated agents.

Constrain automation with narrowly scoped, time-limited permissions, action allowlists and rate limits, policy checks, independent safety constraints, and human approval for high-impact changes. Separate training, inference, management, and safety telemetry paths.

Continuously monitor system and physical-layer indicators, compare observed behavior with approved baselines and safety limits, and investigate anomalies using correlated evidence. Prepare tested safe-mode and recovery playbooks.

### High-level attack and failure categories

The following categories support threat modeling and defensive planning; they are not an exhaustive list or operational instructions.

| Category | Examples and potential effects |
| --- | --- |
| Radio and physical-layer interference | Jamming or harmful interference, spoofed or manipulated signals, positioning/timing deception, and exploitation of weak or misconfigured radio parameters can degrade availability and trust. |
| Physical infrastructure and environment | Unauthorized site or equipment access, tampering with antennas/cabling, power or cooling disruption, environmental damage, and compromise of exposed edge equipment can create cascading failures. |
| RAN, transport, and control signaling | Malformed or abusive signaling, protocol or configuration weaknesses, routing/backhaul disruption, and manipulation of control-plane information can cause service degradation or redirect traffic. |
| Sensors, telemetry, and data integrity | Forged, replayed, missing, delayed, or biased measurements and logs can conceal faults, trigger incorrect controls, or contaminate operational and training data. |
| AI/ML pipeline and model | Training-data poisoning, model tampering or substitution, adversarial inputs, extraction or leakage, drift, and compromised dependencies can produce unsafe or misleading decisions. |
| Agents, APIs, and automation | Compromised agent identities, excessive tool permissions, prompt or context manipulation, unauthorized API actions, and unsafe feedback loops can turn a limited compromise into broad operational impact. |
| Identity, software, and supply chain | Stolen credentials, weak key lifecycle, compromised updates or build systems, counterfeit or altered components, and unverified model/software provenance can undermine trust in the stack. |
| Availability, safety, and recovery | Denial of service, cascading failures, resource exhaustion, destructive changes, and attacks on backup, failover, or recovery dependencies can interrupt mission-critical services. |

## TCC and mission-critical operation or communications

For TCC deployments and other mission-critical services, include the operational threat model, service criticality, users, and safety constraints in policy and risk decisions. Preserve availability through redundancy, congestion management, prioritized service, and tested fallback.

Prioritize essential communications under congestion, isolate faults and compromised components, and maintain a secure fallback mode with explicit limits and expiry. Test loss of connectivity to critical dependencies and recovery under degraded conditions.

## Standards and assurance crosswalk

| Framework | Design application | Assurance evidence |
| --- | --- | --- |
| 3GPP, especially TS 33.501 | Use the 5G system security architecture and procedures as the baseline for subscriber authentication, key handling, and protection of 5G interfaces. | Architecture and interface mapping, procedure conformance, security test results. |
| GSMA, including NESAS and the GSMA 5G security guidance | Apply network-equipment lifecycle assurance and telecom-specific security guidance to procurement, supplier evaluation, and operation. | Supplier evidence, secure development controls, acceptance and validation records. |
| ETSI | Apply relevant telecom and NFV security specifications to virtualized network functions, cloud infrastructure, and management interfaces. | Hardening baselines, isolation tests, vulnerability remediation tracking. |
| NIST CSF 2.0, SP 800-207, and applicable SP 800-53 controls | Organize governance and risk outcomes, implement zero-trust access decisions, and select/test technical and operational controls. | Risk assessments, control mappings, access decisions, and monitoring outputs. |
| ISO/IEC 27001:2022 | Operate the framework within a scoped information security management system, including risk treatment and continual improvement. | Defined ISMS scope, risk-treatment records, internal audit results, and management review. |

This is a practical mapping, not a statement that the frameworks are interchangeable. Maintain a deployment-specific control register with the exact standard edition and clause/control, implementation status, exceptions, and evidence.

## Validation and lifecycle management

Before deployment, threat-model each service and trust boundary; verify __cryptographic identity__ and authorization paths; test segmentation/micro segmentation (i.e., how to combine traditional network segmentation with workload- and service-level isolation); and validate logging, retention, and recovery. Reassess after changes, incidents, and major software or topology updates.

## 5G control- and user-plane vulnerability review

This section consolidates the attached survey, *Investigating Security Vulnerabilities in 5G Control and User Planes: Attack Patterns and Protection Strategies*, as an additional threat-modeling reference for the repository.

### Scope, contribution, and analytical position

The paper is a vulnerability-prioritized survey of 5G Standalone (SA) control-plane, user-plane, and cross-plane weaknesses. Its contribution is to map reported threats to 5G network functions and interfaces, then rank them by practical impact and exploitability rather than treating all weaknesses equally.

### Review protocol and architecture map

The authors describe a PRISMA-aligned literature review covering 2020–2025. They searched IEEE Xplore, ACM Digital Library, SpringerLink, Google Scholar, NVD/CVE records, GSMA material, 3GPP security references, and related technical sources to consolidate attack patterns and defenses.

The paper classifies exposure by the primary affected domain:

- **Control plane:** UE/gNB signaling and N1/N2, AMF/SMF/AUSF/UDM/PCF, service-based interfaces (SBI), and SMF–UPF session control over N4/PFCP.
- **User plane:** UPF forwarding, GTP-U tunnels such as N3/N9, and traffic crossing slice boundaries.
- **Cross-plane and shared infrastructure:** slice isolation, shared-resource contention and side channels, common data repositories, virtualization/orchestration, and radio/spectrum conditions that affect both control and user flows.

The following diagrams separate the concern areas so they remain easy to read in GitHub’s renderer.

#### Diagram 5. 5G reference architecture with representative attack boundaries

```mermaid
flowchart LR
    UE["UE"] <-->|"Uu / radio"| RAN["gNB / NG-RAN"]

    subgraph CP["5G control plane"]
        AMF["AMF"]
        SMF["SMF"]
        CPFunctions["AUSF / UDM / PCF / NRF / NEF"]
        AMF <-->|"SBI"| CPFunctions
        AMF <-->|"N11"| SMF
    end

    subgraph UP["5G user plane"]
        UPF["UPF"]
        DN["Data network"]
        UPF <-->|"N6"| DN
    end

    subgraph Shared["Shared data and cloud-native infrastructure"]
        UDR["UDR / shared data"]
        Runtime["CNF runtime / orchestration"]
        Slices["Shared slice resources"]
    end

    RAN <-->|"N2 / NGAP"| AMF
    UE -.->|"N1 / NAS via RAN"| AMF
    RAN <-->|"N3 / GTP-U"| UPF
    SMF <-->|"N4 / PFCP"| UPF
    CPFunctions <-->|"SBI / data access"| UDR
    Runtime -.->|"isolation / supply chain"| AMF
    Runtime -.->|"isolation / supply chain"| UPF
    Slices -.->|"shared-resource boundary"| RAN
    Slices -.->|"shared-resource boundary"| UPF

    RadioThreat["SSB jamming / spoofing\nspectrum interference"] -.-> RAN
    SignalingThreat["NGAP / registration floods\nregistration MitM"] -.-> AMF
    APIThreat["SBI/API abuse\nidentifier exposure"] -.-> CPFunctions
    PFCPThreat["PFCP association abuse"] -.-> SMF
    PFCPThreat -.-> UPF
    UserThreat["GTP-U amplification\nuser-traffic interception"] -.-> UPF
    SliceThreat["Inter-slice leakage\nresource contention"] -.-> Slices
    ContainerThreat["Container escape\norchestration compromise"] -.-> Runtime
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
| Container and orchestration security | Untrusted or altered images, supply-chain compromise, excessive container privileges, runtime escapes, and exposed orchestration credentials can break workload isolation. | Enforce signed images, least privilege, runtime hardening, and continuous provenance checks. |
| Control-plane denial of service | NGAP signaling floods and registration/paging storms can consume AMF/UDM capacity; signaling may be costly to process even when rejected. | Apply signaling validation, rate limits, admission control, and anomaly detection. |
| User-plane denial of service and visibility | GTP-U echo amplification can turn a compromised network element into a traffic amplifier; limited internal user-plane visibility can delay detection of abuse. | Track user-plane anomalies, constrain forwarding behavior, and inspect supported telemetry. |
| PFCP / N4 | Association flooding or weak peer/node validation can exhaust SMF state or enable unauthorized association and forwarding-rule changes, bridging control decisions to user-plane impact. | Authenticate peers, validate PFCP state transitions, and monitor session-control anomalies. |
| MitM and access paths | The survey discusses constrained exposure during initial registration before security activation, radio-access impersonation scenarios, and compromised untrusted non-3GPP access. | Reduce pre-security exposure, verify access-path identity, and protect alternative access channels. |
| Synchronization, jamming, and spoofing | SSB interference/jamming can disrupt synchronization and availability; spoofed or manipulated signals and physical tampering can mislead devices or impair access. | Improve radio monitoring, spectrum awareness, and resilience to synchronization disruption. |
| Spectrum slicing and isolation | Unauthorized spectrum use or inter-slice interference can degrade slice QoS; logical slices sharing RAN, backhaul, or compute may leak information through contention. | Enforce slice isolation, resource bounds, and cross-slice anomaly detection. |
| Control-plane APIs and identity | Weak SBI/API authorization or input handling can expose NF services and common data. Control-plane identifier exposure (for example, IMEI/PEI or 5G-GUTI) can enable tracking or correlation. | Protect APIs with least privilege, input validation, and identifier minimization. |
| AKA and software-defined networking | The paper discusses literature claims about replay/session-confusion or integrity assumptions in AKA and notes software-defined control as an expanded programmability surface. | Validate protocol implementations, keep control logic tightly governed, and monitor for misuse of programmability. |

The mapping is useful for Security Hub telemetry and risk correlation: associate an alert with its NF, interface, plane, slice, asset owner, and evidence confidence. Keep enforcement at the relevant control point instead of inserting new unvalidated forwarding paths.

### Criticality scoring and risk prioritization

The paper describes a semi-quantitative score combining exploit probability, impact, real-world likelihood, and CVSS-derived severity, with inputs normalized to a 0–1 scale. Its narrative formula is intended to prioritize issues that are both realistic and operationally important.

The survey’s overall prioritization is still useful qualitatively:

1. **Urgent assessment:** control-plane signaling/registration floods and container-runtime or orchestration compromise, because they can affect core availability or cross NF isolation.
2. **High-impact follow-up:** PFCP association abuse, GTP-U amplification and user-plane interception, access-path MitM, AKA implementation assumptions, and inter-slice interference/isolation.
3. **Context-dependent monitoring:** SSB jamming/spoofing and control-plane identifier exposure, whose impact depends on radio conditions, exposure, and service context.

Operators should independently score each threat using local exposure, exploit evidence, service/safety impact, existing controls, and recovery capability. Priorities must reflect actual architecture, not only published severity.

### Mitigation synthesis and implications for the Security Hub

The paper’s mitigation taxonomy spans identity/data protection, secure architecture, continuous monitoring and threat intelligence, personnel awareness, governance and collaboration, supply-chain control, and resilience.

- Give first attention to NF signaling overload protections, container/runtime isolation and provenance, authenticated N4/PFCP peers, and user-plane DDoS visibility.
- Harden SBI and exposed APIs with NF identity, least-privilege authorization, input validation, rate limits, and auditable policy changes; protect subscriber data and identifiers through minimization.
- Continuously correlate control-plane events, UPF telemetry, slice/resource behavior, software inventory, and infrastructure findings, while preserving privacy and separating operational control from investigative visibility.
- Test mitigations for performance and availability effects—including processing, latency, resource use, and guard-band costs—and define safe fallback behavior for mission-critical services.
- Track each finding to a specific asset/interface, evidence source, control owner, remediation, and retest. Distinguish a standards gap from a deployment/configuration gap; standards coverage does not automatically mean deployment safety.

The survey concludes that control-plane signaling and virtualized infrastructure dominate its immediate concern, while user-plane monitoring and practical slice isolation remain under-addressed. It identifies these as important follow-on areas for both researchers and operators.

**Source:** S. T. Aiello, B. P. Rimal, F. T. Sheldon, and Y. Wang, “Investigating Security Vulnerabilities in 5G Control and User Planes: Attack Patterns and Protection Strategies,” *Journal of Cybersecurity and Privacy*, 2025.

## Refrences
Considering all security specifications and standardization aligned with international standards (e.g., 3GPP, GSMA, ETSI, NIST, ISO 27001, etc.), 
best practices (e.g., defense in depth, zero trust architecture, adaptive security mechanism, Cryptographic security signature, Trusted boudaries,
hardening in multiple network elements (e.g., Minimum Baseline Security Standard (MBSS) for hardening the configuration of telecom network elements) 
and organizational security policies.

# Security Hub framework design for 5G core networks (draft) 

This repository proposes a Network Security Hub for assessing and clearing devices before they access a 5G core network. Device cryptographic identification is one input to access decisions. 
It does not replace baseline subscriber authentication, authorization, or ongoing security monitoring as in legacy.

## Security objectives

The design targets alignment with 3GPP, GSMA, ETSI, NIST, and ISO/IEC 27001 security requirements. It applies defense in depth across the device, access network, 5G core, cloud/virtualization, management, and operational layers; zero-trust access; and risk-adaptive security. This is a design target, not a claim of certification or verified compliance. Operators must assess applicable editions, national requirements, deployment scope, and evidence before asserting compliance. Something that is becoming increasingly important as AI moves from experiments to mission-critical infrastructure.

# Security Hub framework design for 5G CN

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
| Device and identity | Verify device credentials and cryptographic signatures, certificate validity and revocation, secure boot/attestation where supported, and software/inventory status. Bind identity to a subscriber, purpose, and authorized service. |
| Access and transport | Apply 5G authentication and key-management procedures, mutual authentication where supported, protected signaling/user-plane transport, segmentation, and rate limits. Do not treat network location as proof of trust. |
| 5G core and services | Enforce least-privilege authorization between network functions, secure service-based interfaces, validate API inputs, protect credentials and keys, and isolate tenants and workloads. |
| Cloud, virtualization, and supply chain | Harden hosts and containers, restrict administrative interfaces, separate management and workload planes, maintain signed and traceable software artifacts, assess suppliers, and monitor vulnerabilities and configuration drift. |
| Security Hub and operations | Centralize policy decisions and auditable security events; protect the Hub as a critical control plane; use role separation, strong administrator authentication, tamper-resistant logs, and controlled policy changes. |
| Governance and recovery | Maintain risk assessments, asset ownership, incident response and recovery plans, access reviews, evidence of control operation, and continual improvement. Apply information classification, retention, and privacy requirements. |

## Core network architectures and flows

The diagrams below cover the main functions and end-to-end paths for non-roaming 5G standalone (SA) and LTE/Evolved Packet Core (EPC) access. They are logical reference architectures, not deployment inventories or exhaustive maps of every optional 3GPP interface. Functions may be distributed or combined; roaming, interworking, non-3GPP access, and deployment-specific redundancy require additional paths. Solid links show standardized connectivity; dotted links show logical signaling or the proposed Security Hub integration, as labeled. Arrows indicate interaction paths, not every message direction; user traffic is bidirectional.

### 5G SA Core network

```mermaid
flowchart TB
    subgraph Access5G["Device and NG-RAN"]
        UE5["UE - User Equipment"]
        gNB["gNB - 5G base station"]
        UE5 <-->|"Uu - radio"| gNB
    end

    subgraph Control5G["5GC control plane - service-based architecture"]
        SBI["Service-based interfaces (SBI) - logical connectivity"]
        AMF["AMF - Access and Mobility Management"]
        SMF["SMF - Session Management"]
        NSSF["NSSF - Network Slice Selection"]
        NRF["NRF - NF Repository"]
        AUSF["AUSF - Authentication Server"]
        UDM["UDM - Unified Data Management"]
        PCF["PCF - Policy Control"]
        UDR["UDR - Unified Data Repository"]
        NEF["NEF - Network Exposure"]
        CHF["CHF - Charging"]
        SCP["SCP - Service Communication Proxy"]
        AMF <-->|"Namf"| SBI
        SMF <-->|"Nsmf"| SBI
        NSSF <-->|"Nnssf"| SBI
        NRF <-->|"Nnrf - discovery and NF registration"| SBI
        AUSF <-->|"Nausf"| SBI
        UDM <-->|"Nudm"| SBI
        PCF <-->|"Npcf"| SBI
        UDR <-->|"Nudr"| SBI
        NEF <-->|"Nnef"| SBI
        CHF <-->|"Nchf"| SBI
        SCP <-->|"Optional indirect SBI routing"| SBI
    end

    subgraph User5G["5GC user plane and services"]
        UPF["UPF - User Plane Function"]
        DN5["DN - Internet, enterprise, or IMS services"]
        UPF <-->|"N6 - data forwarding"| DN5
    end

    UE5 -.->|"N1 - logical NAS signaling via gNB"| AMF
    gNB <-->|"N2 - NGAP / SCTP"| AMF
    gNB <-->|"N3 - GTP-U user traffic"| UPF
    SMF <-->|"N4 - PFCP control"| UPF
    AF5["AF - Application Function"]
    AF5 <-->|"Controlled exposure via NEF"| NEF
    AF5 <-->|"N5 - trusted AF policy interaction"| PCF
    Hub5["Proposed Security Hub - posture, risk, audit"]
    Hub5 -.->|"Operator-defined policy integration - not a 3GPP interface"| PCF
```

The SBI box is a drawing aid, not an extra network function or a mandatory central bus. NF consumers invoke producer services directly or indirectly through an SCP according to the deployment model; not every NF communicates with every other NF. Service labels identify the producer APIs, while reference points below identify key NF relationships. N1 is a logical UE–AMF association carried over the radio and N2 path, not a direct physical connection.

| Flow | Key signaling and outcome |
| --- | --- |
| NF discovery and slice selection | NFs register profiles and service availability with the NRF and discover authorized producers using **Nnrf**. The AMF consults the NSSF using **N22 / Nnssf** for slice selection; subscription, availability, and operator policy constrain the allowed slices. |
| Registration and access | UE sends a NAS Registration Request over **N1**, relayed by the gNB over **N2**. The AMF coordinates identity, authentication, NAS security, subscription checks, and registration acceptance; **N8 / Nudm** supports access to UDM registration/subscription services. |
| Authentication and keys | AMF invokes AUSF over **N12 / Nausf**; AUSF uses UDM over **N13 / Nudm** for authentication support. UDM's authentication credential processing function (ARPF) handles home-network credentials. **5G-AKA or EAP-AKA'**, as applicable, establishes authenticated access and key material; NAS and access-stratum security are activated in their respective procedures. Device posture does not replace this process. |
| PDU session establishment | UE requests a PDU session through AMF; AMF invokes SMF over **N11 / Nsmf**. SMF obtains session subscription data through **N10 / Nudm**, selects a UPF, and establishes **N4 / PFCP** rules. N1/N2 session signaling configures UE and gNB resources and N3 tunnel information before user traffic is forwarded. |
| Policy, application influence, and data | AMF obtains access/mobility policy over **N15 / Npcf**; SMF obtains session policy over **N7 / Npcf**. PCF uses **N36 / Nudr**, UDM uses **N35 / Nudr**, and NEF can use **N37 / Nudr** for authorized repository access. A trusted AF can use **N5** toward PCF; external/untrusted AF access is mediated by NEF with authorization and filtering. |
| Charging | SMF exchanges charging requests and usage information with CHF over **Nchf**. UPF usage reporting reaches SMF over N4; charging can affect session handling according to operator policy. |
| User-plane forwarding and lifecycle | **UE ↔ gNB ↔ UPF ↔ DN** uses Uu, **N3 / GTP-U**, and **N6**. SMF programs packet detection, forwarding, QoS enforcement, and usage reporting in UPF over N4; multiple UPFs may add **N9 / GTP-U** links (not shown). Mobility updates tunnels, and session release removes the associated resources and forwarding state. AMF, SMF, and the SBI are not in the user-data path. |

**Security Hub observation and enforcement:** collect authorized NF/API security events, device-attestation results where supported, and user-plane anomaly/usage telemetry through operator-defined management and analytics integrations (not all shown). Feed risk decisions into policy and admission controls through supported integration points; PCF/SMF and UPF remain responsible for standard policy/session enforcement. Protect SBI with authenticated, authorized service access, TLS and applicable OAuth 2.0 controls; protect N2/N3/N4 transport according to trust boundaries, restrict exposure through NEF, and isolate slices and management access. Do not export subscriber keys or raw authentication vectors to the Hub; minimize identity and traffic metadata.

### 4G/LTE EPC Core network

```mermaid
flowchart TB
    subgraph Access4G["Device and E-UTRAN"]
        UE4["UE - User Equipment"]
        eNB["eNodeB - LTE base station"]
        UE4 <-->|"LTE-Uu - radio"| eNB
    end

    subgraph EPC["Evolved Packet Core"]
        MME["MME - Mobility Management Entity"]
        HSS["HSS - Home Subscriber Server"]
        SGW["SGW - Serving Gateway"]
        PGW["PGW - PDN Gateway"]
        PCRF["PCRF - Policy and Charging Rules"]
        MME <-->|"S6a - Diameter authentication and subscription"| HSS
        MME <-->|"S11 - GTPv2-C bearer control"| SGW
        SGW <-->|"S5 - GTPv2-C control and GTP-U data"| PGW
        PCRF <-->|"Gx - Diameter policy and charging rules"| PGW
    end

    UE4 -.->|"Logical NAS signaling via eNodeB"| MME
    eNB <-->|"S1-MME - S1AP / SCTP"| MME
    eNB <-->|"S1-U - GTP-U user traffic"| SGW
    DN4["External PDN - Internet or enterprise"]
    IMS["IMS - IP Multimedia Subsystem, including P-CSCF"]
    PGW <-->|"SGi - IP data"| DN4
    PGW <-->|"SGi - IMS PDN connectivity"| IMS
    IMS <-->|"Rx - P-CSCF as AF, media policy"| PCRF
    IMS <-->|"Cx - I-CSCF / S-CSCF subscriber services"| HSS
    Hub4["Proposed Security Hub - posture, risk, audit"]
    Hub4 -.->|"Operator-defined policy integration - not a 3GPP interface"| PCRF
```

This shows the GTP-based EPC option with integrated gateway control/user-plane functions. **S5** connects SGW and PGW within a PLMN; **S8** is the corresponding inter-PLMN reference point for applicable roaming deployments (not shown). IMS is an optional service domain reached through packet connectivity, not a mandatory hop for Internet traffic; its internal CSCF/media architecture is abbreviated.

| Flow | Key signaling and outcome |
| --- | --- |
| EPS attach and location registration | UE sends a NAS Attach Request via eNodeB and **S1-MME** to MME. MME coordinates identity, security, and location registration with HSS over **S6a**; subscription and APN authorization determine permitted packet-data access. |
| Authentication and keys | MME retrieves authentication vectors from HSS over S6a and conducts **EPS-AKA** with UE. The resulting key hierarchy supports NAS security between UE/MME and access-stratum security between UE/eNodeB. The Hub's posture checks supplement, but do not replace, subscriber authentication. |
| PDN connection and default bearer | Typically alongside initial attach, MME selects SGW/PGW and sends a Create Session request over **S11**; SGW forwards it over **S5** to PGW. PGW allocates the UE's PDN address and obtains applicable policy. MME/eNodeB establish the radio and S1 bearer resources, and S11 bearer updates convey tunnel endpoints; Attach Accept/default EPS bearer activation completes connectivity. |
| Policy and dedicated bearers | PCRF supplies policy and charging-control rules over **Gx** to the policy and charging enforcement function (PCEF) in PGW. When authorized QoS needs a dedicated bearer, PGW initiates bearer creation via **S5 → SGW → S11 → MME → S1-MME → eNodeB**, with NAS bearer signaling to UE. |
| IMS voice and multimedia | UE obtains IMS PDN connectivity, then performs SIP registration through P-CSCF toward the IMS core. IMS authentication/subscriber services use **Cx** between I-CSCF/S-CSCF and HSS, distinct from EPS-AKA. P-CSCF supplies media-session requirements over **Rx** to PCRF; Gx rules can trigger dedicated bearers for VoLTE media. SIP and media use packet bearers, not MME's signaling path. |
| User-plane forwarding and lifecycle | **UE ↔ eNodeB ↔ SGW ↔ PGW ↔ external PDN/IMS** uses LTE-Uu, **S1-U / GTP-U**, **S5 / GTP-U**, and **SGi / IP**. SGW anchors access mobility; PGW provides PDN connectivity and policy enforcement. Handover/path-switch procedures update tunnels, and detach/PDN disconnection releases bearers and gateway state. MME, HSS, and PCRF do not forward user payload. |

**Security Hub observation and enforcement:** correlate authorized MME/HSS authentication events, Diameter and GTP signaling anomalies, gateway telemetry, and IMS events. Apply risk decisions through operator-supported admission and PCRF/PCEF policy integrations; do not insert the Hub as an undocumented S1/S6a/Gx intermediary. Filter and rate-limit Diameter/GTP at trust boundaries, secure transport and administrative access, segment control/user/IMS domains, and protect subscriber identifiers and key material. LTE radio user-plane protection is not equivalent to end-to-end application protection; apply appropriate transport/application security beyond the radio link.

For procedure and security detail, use the applicable releases of **3GPP TS 23.501, 23.502, and 33.501** for 5GS; **TS 23.401, 23.203, and 33.401** for EPC and policy control; and **TS 23.228 and 33.203** for IMS. The Hub integrations above are proposal-specific and need deployment-specific threat modeling and assurance evidence.

## Zero-trust and adaptive security access

Every access request is evaluated using verified identity, device posture, requested resource, service purpose, and current risk. Grant only the minimum necessary scope and duration. Reassess access when credentials, posture, behavior, threat intelligence, or network conditions change; revoke or step up authentication when risk exceeds policy. Decisions must be explainable and logged. No device, user, network segment, or previously approved session is implicitly trusted.

The Hub should fail securely for new or elevated access when required identity or policy checks cannot be completed. Existing mission-critical sessions must follow a pre-approved, narrowly scoped degraded-mode policy rather than an unreviewed fail-open; every exception must be time-bounded, observable, and auditable.

## TCC and mission-critical operation or communications

For TCC deployments and other mission-critical services, include the operational threat model, service criticality, users, and safety constraints in policy and risk decisions. Preserve availability through redundant Hub instances and dependencies, geographically separated recovery where feasible, tested backups, capacity and overload protection, and monitored failover. Define and test recovery-time and recovery-point objectives with service owners.

Prioritize essential communications under congestion, isolate faults and compromised components, and maintain a secure fallback mode with explicit limits and expiry. Test loss of connectivity to the Hub, identity/key services, time sources, and monitoring systems. Security controls and recovery procedures must be reviewed with mission owners so availability mechanisms do not silently bypass authentication or authorization.

## Standards and assurance crosswalk

| Framework | Design application | Assurance evidence |
| --- | --- | --- |
| 3GPP, especially TS 33.501 | Use the 5G system security architecture and procedures as the baseline for subscriber authentication, key handling, and protection of 5G interfaces. | Architecture and interface review; configuration and interoperability test results against the applicable release. |
| GSMA, including NESAS and the GSMA 5G security guidance | Apply network-equipment lifecycle assurance and telecom-specific security guidance to procurement, supplier evaluation, and operation. | Supplier assurance, product/lifecycle evidence, vulnerability handling, and deployment risk assessments. |
| ETSI | Apply relevant telecom and NFV security specifications to virtualized network functions, cloud infrastructure, and management interfaces. | Hardening baselines, isolation tests, vulnerability/configuration assessments, and operational records. |
| NIST CSF 2.0, SP 800-207, and applicable SP 800-53 controls | Organize governance and risk outcomes, implement zero-trust access decisions, and select/test technical and operational controls. | Current risk register, control ownership, test results, incident exercises, and corrective actions. |
| ISO/IEC 27001:2022 | Operate the framework within a scoped information security management system, including risk treatment and continual improvement. | Defined ISMS scope, risk-treatment records, control applicability, internal audit, and management review. |

This is a practical mapping, not a statement that the frameworks are interchangeable. Maintain a deployment-specific control register with the exact standard edition and clause/control, implementation owner, applicability rationale, evidence, review date, and identified gaps. Resolve conflicts using applicable law, regulator/operator requirements, and documented risk acceptance.

## Validation and lifecycle management

Before deployment, threat-model each service and trust boundary; verify __cryptographic identity__ and authorization paths; test segmentation/micro segmentation (i.e., how to combine traditional network firewalling concepts with modern microsegmentation approaches and test), failover, degraded operation, recovery, and audit trails; and assess suppliers and software components. Reassess after material architecture, threat, or standard changes. Track findings to remediation and retest, and keep compliance claims limited to controls supported by current evidence.

## Refrences
Considering all security specifications and standardization aligned with international standards (e.g., 3GPP, GSMA, ETSI, NIST, ISO 27001, etc.), 
best practices (e.g., defense in depth, zero trust architecture, adaptive security mechanism, Cryptographic security signature, Trusted boudaries,
hardening in multiple network elements (e.g., Minimum Baseline Security Standard (MBSS) for hardening the configuration of telecom network elements) 
and organizational security policies.

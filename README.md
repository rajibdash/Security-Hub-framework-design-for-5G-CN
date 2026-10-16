# Security Hub framework design for 5G core networks (draft) 

This repository proposes a Network Security Hub for assessing and clearing devices before they access a 5G core network. Device cryptographic identification is one input to access decisions. 
It does not replace baseline subscriber authentication, authorization, or ongoing security monitoring as in legacy.

## Security objectives

The design targets alignment with 3GPP, GSMA, ETSI, NIST, and ISO/IEC 27001 security requirements. It applies defense in depth across the device, access network, 5G core, cloud/virtualization, management, and operational layers; zero-trust access; and risk-adaptive security. This is a design target, not a claim of certification or verified compliance. Operators must assess applicable editions, national requirements, deployment scope, and evidence before asserting compliance. Something that is becoming increasingly important as AI moves from experiments to mission-critical infrastructure.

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
| Device and identity | Verify device credentials and cryptographic signatures, certificate validity and revocation, secure boot/attestation where supported, and software/inventory status. Bind identity to a subscriber, purpose, and authorized service. |
| Access and transport | Apply 5G authentication and key-management procedures, mutual authentication where supported, protected signaling/user-plane transport, segmentation, and rate limits. Do not treat network location as proof of trust. |
| 5G core and services | Enforce least-privilege authorization between network functions, secure service-based interfaces, validate API inputs, protect credentials and keys, and isolate tenants and workloads. |
| Cloud, virtualization, and supply chain | Harden hosts and containers, restrict administrative interfaces, separate management and workload planes, maintain signed and traceable software artifacts, assess suppliers, and monitor vulnerabilities and configuration drift. |
| Security Hub and operations | Centralize policy decisions and auditable security events; protect the Hub as a critical control plane; use role separation, strong administrator authentication, tamper-resistant logs, and controlled policy changes. |
| Governance and recovery | Maintain risk assessments, asset ownership, incident response and recovery plans, access reviews, evidence of control operation, and continual improvement. Apply information classification, retention, and privacy requirements. |

## Core network architectures and flows

The diagrams below cover the main functions and end-to-end paths for **non-roaming 5G standalone (SA)** and **4G/LTE Evolved Packet Core (EPC)** access.

These are logical reference architectures, not deployment inventories or exhaustive maps of every optional 3GPP interface. Functions may be distributed or combined; roaming, interworking, non-3GPP access, and deployment-specific redundancy require additional paths.

**How to read the diagrams**

- **Solid links:** standardized connectivity, labeled with the interface and its purpose.
- **Dotted links:** logical signaling or the proposed Security Hub integration, as labeled.
- **Arrows:** interaction paths, not a message sequence. User traffic is bidirectional.
- **Short node labels:** function acronyms and roles; full names appear below each view.

The 5G architecture is split into two complementary views to keep the access/session path separate from supporting services. Neither view places the Security Hub in the user-data path.

### 5G SA Core network

#### Access, sessions, policy, and user traffic

```mermaid
flowchart TB
    subgraph Access5G["Device and NG-RAN"]
        UE5["UE<br/>Device"]
        gNB["gNB<br/>5G base station"]
        UE5 <-->|"Uu: radio"| gNB
    end

    subgraph Control5G["5GC control plane"]
        AMF["AMF<br/>Access and mobility"]
        SMF["SMF<br/>Sessions"]
        PCF["PCF<br/>Policy"]
        AMF <-->|"N11: session setup"| SMF
        AMF <-->|"N15: access policy"| PCF
        SMF <-->|"N7: session policy"| PCF
    end

    subgraph User5G["User plane and services"]
        UPF["UPF<br/>Packet forwarding"]
        DN5["DN<br/>Internet / enterprise / IMS"]
        UPF <-->|"N6: data"| DN5
    end

    UE5 -.->|"N1: NAS via gNB"| AMF
    gNB <-->|"N2: access signaling"| AMF
    gNB <-->|"N3: GTP-U data"| UPF
    SMF <-->|"N4: PFCP rules"| UPF
    Hub5["Proposed Security Hub<br/>Posture / risk / audit"]
    Hub5 -.->|"Proposed policy input"| PCF
```

*5G SA access/session view: AMF coordinates access, SMF manages sessions, and UPF forwards user traffic.*

- **Registration:** UE → gNB → AMF; N1 is a logical UE–AMF association carried over the radio and N2 path, not a direct physical connection.
- **Session and policy:** AMF → SMF; PCF supplies access/session policy, and SMF installs UPF rules.
- **User traffic:** UE ↔ gNB ↔ UPF ↔ DN. AMF, SMF, and the service-based interfaces (SBI) do not forward user payload.
- **Hub integration:** the dotted policy input is operator-defined, **not a standardized 3GPP interface**.

**Function names:** UE — User Equipment; AMF — Access and Mobility Management Function; SMF — Session Management Function; PCF — Policy Control Function; UPF — User Plane Function; DN — Data Network.

#### Authentication, discovery, and supporting services

```mermaid
flowchart TB
    subgraph Consumers5G["Core functions from the access/session view"]
        AMFs["AMF"]
        SMFs["SMF"]
        PCFs["PCF"]
    end

    subgraph Identity5G["Authentication and subscriber data"]
        AUSF["AUSF<br/>Authentication"]
        UDM["UDM<br/>Subscriber data"]
        UDR["UDR<br/>Data repository"]
        AUSF <-->|"N13: auth support"| UDM
        UDM <-->|"N35: data access"| UDR
    end

    subgraph Support5G["Discovery, slicing, and charging"]
        NRF["NRF<br/>NF discovery"]
        NSSF["NSSF<br/>Slice selection"]
        CHF["CHF<br/>Charging"]
    end

    subgraph Exposure5G["Application exposure"]
        AF5["AF<br/>Application"]
        NEF["NEF<br/>Controlled exposure"]
        AF5 <-->|"Authorized exposure"| NEF
    end

    AMFs <-->|"N12: authentication"| AUSF
    AMFs <-->|"N8: subscription"| UDM
    SMFs <-->|"N10: session data"| UDM
    PCFs <-->|"N36: policy data"| UDR
    NEF <-->|"N37: data access"| UDR
    AMFs <-->|"N22: slice selection"| NSSF
    AMFs <-->|"Nnrf: discovery"| NRF
    SMFs <-->|"Nchf: charging"| CHF
    AF5 <-->|"N5: trusted AF policy"| PCFs
```

*5G SA supporting-services view: authentication, subscriber data, slice selection, discovery, charging, and application exposure.*

- **Authentication:** AMF → AUSF → UDM; device posture supplements subscriber authentication.
- **Discovery:** the AMF–NRF link is representative; NFs register and discover authorized services through NRF.
- **Applications:** trusted AFs can use N5; external/untrusted AF access is mediated by NEF with authorization and filtering.

**Function names:** AUSF — Authentication Server Function; UDM — Unified Data Management; UDR — Unified Data Repository; NRF — Network Repository Function; NSSF — Network Slice Selection Function; CHF — Charging Function; AF — Application Function; NEF — Network Exposure Function.

**SBI routing:** NF consumers invoke producer services directly or indirectly through an optional Service Communication Proxy (SCP), according to the deployment model. There is no extra network function or mandatory central bus implied by these views, and not every NF communicates with every other NF.

Producer API names are **Namf, Nsmf, Nnssf, Nnrf, Nausf, Nudm, Npcf, Nudr, Nnef, and Nchf**. Reference-point labels in the diagrams identify key NF relationships; the flow details below pair them with the relevant APIs.

#### 5G SA flow details

##### Discovery and slice selection

NFs register profiles and service availability with the NRF and discover authorized producers using **Nnrf**. The AMF consults the NSSF using **N22 / Nnssf** for slice selection; subscription, availability, and operator policy constrain the allowed slices.

##### Registration and authentication

UE sends a NAS Registration Request over **N1**, relayed by the gNB over **N2 (NGAP / SCTP)**. The AMF coordinates identity, authentication, NAS security, subscription checks, and registration acceptance; **N8 / Nudm** supports access to UDM registration/subscription services.

AMF invokes AUSF over **N12 / Nausf**; AUSF uses UDM over **N13 / Nudm** for authentication support. UDM's authentication credential processing function (ARPF) handles home-network credentials.

**5G-AKA or EAP-AKA'**, as applicable, establishes authenticated access and key material. NAS and access-stratum security are activated in their respective procedures. Device posture does not replace this process.

##### PDU session establishment

UE requests a PDU session through AMF; AMF invokes SMF over **N11 / Nsmf**. SMF obtains session subscription data through **N10 / Nudm**, selects a UPF, and establishes **N4 / PFCP** rules.

N1/N2 session signaling configures UE and gNB resources and N3 tunnel information before user traffic is forwarded.

##### Policy, application influence, and charging

- **Access and session policy:** AMF obtains access/mobility policy over **N15 / Npcf**; SMF obtains session policy over **N7 / Npcf**.
- **Repository access:** PCF uses **N36 / Nudr**, UDM uses **N35 / Nudr**, and NEF can use **N37 / Nudr** for authorized repository access.
- **Application influence:** a trusted AF can use **N5** toward PCF; external/untrusted AF access is mediated by NEF with authorization and filtering.
- **Charging:** SMF exchanges charging requests and usage information with CHF over **Nchf**. UPF usage reporting reaches SMF over N4; charging can affect session handling according to operator policy.

##### User-plane forwarding and lifecycle

**UE ↔ gNB ↔ UPF ↔ DN** uses Uu, **N3 / GTP-U**, and **N6**. SMF programs packet detection, forwarding, QoS enforcement, and usage reporting in UPF over N4; multiple UPFs may add **N9 / GTP-U** links (not shown).

Mobility updates tunnels, and session release removes the associated resources and forwarding state. AMF, SMF, and the SBI are not in the user-data path.

#### Security Hub observation and enforcement in 5G

- **Observe:** collect authorized NF/API security events, device-attestation results where supported, and user-plane anomaly/usage telemetry through operator-defined management and analytics integrations (not all shown).
- **Enforce:** feed risk decisions into policy and admission controls through supported integration points. PCF/SMF and UPF remain responsible for standard policy/session enforcement.
- **Protect interfaces:** protect SBI with authenticated, authorized service access, TLS and applicable OAuth 2.0 controls. Protect N2/N3/N4 transport according to trust boundaries, restrict exposure through NEF, and isolate slices and management access.
- **Minimize sensitive data:** do not export subscriber keys or raw authentication vectors to the Hub; minimize identity and traffic metadata.

### 4G/LTE EPC Core network

#### Attach, bearers, IMS, and user traffic

```mermaid
flowchart TB
    subgraph Access4G["Device and E-UTRAN"]
        UE4["UE<br/>Device"]
        eNB["eNodeB<br/>LTE base station"]
        UE4 <-->|"LTE-Uu: radio"| eNB
    end

    subgraph Control4G["EPC control and policy"]
        MME["MME<br/>Mobility and attach"]
        HSS["HSS<br/>Subscriber and auth data"]
        PCRF["PCRF<br/>Policy and charging"]
        MME <-->|"S6a: authentication"| HSS
    end

    subgraph Gateways4G["EPC gateways"]
        SGW["SGW<br/>Serving gateway"]
        PGW["PGW<br/>PDN gateway / PCEF"]
        SGW <-->|"S5: control + data"| PGW
    end

    subgraph Services4G["External networks and services"]
        DN4["PDN<br/>Internet / enterprise"]
        IMS["IMS<br/>Includes P-CSCF"]
    end

    UE4 -.->|"NAS: via eNodeB"| MME
    eNB <-->|"S1-MME: attach signaling"| MME
    MME <-->|"S11: bearer control"| SGW
    eNB <-->|"S1-U: GTP-U data"| SGW
    PCRF <-->|"Gx: policy rules"| PGW
    PGW <-->|"SGi: IP data"| DN4
    PGW <-->|"SGi: IMS connectivity"| IMS
    IMS <-->|"Rx: media policy"| PCRF
    IMS <-->|"Cx: subscriber services"| HSS
    Hub4["Proposed Security Hub<br/>Posture / risk / audit"]
    Hub4 -.->|"Proposed policy input"| PCRF
```

*4G/EPC view: MME handles attach, SGW/PGW provide packet connectivity, and PCRF supplies bearer policy. IMS is an optional service branch.*

- **Attach and authentication:** UE → eNodeB → MME; MME obtains authentication and subscription data from HSS.
- **Bearers and policy:** MME controls bearer setup through SGW/PGW; PCRF supplies rules to PGW.
- **User traffic:** UE ↔ eNodeB ↔ SGW ↔ PGW ↔ external PDN or IMS. MME, HSS, and PCRF do not forward user payload.
- **IMS:** Rx carries P-CSCF media-policy requirements; Cx connects I-CSCF/S-CSCF subscriber services to HSS.
- **Hub integration:** the dotted policy input is operator-defined, **not a standardized 3GPP interface**.

**Function names:** MME — Mobility Management Entity; HSS — Home Subscriber Server; SGW — Serving Gateway; PGW — PDN Gateway; PDN — Packet Data Network; PCRF — Policy and Charging Rules Function; PCEF — Policy and Charging Enforcement Function; IMS — IP Multimedia Subsystem; P-CSCF — Proxy Call Session Control Function.

This shows the **GTP-based EPC option with integrated gateway control/user-plane functions**. S5 connects SGW and PGW within a PLMN; **S8** is the corresponding inter-PLMN reference point for applicable roaming deployments (not shown).

IMS is an optional service domain reached through packet connectivity, not a mandatory hop for Internet traffic. Its internal CSCF/media architecture is abbreviated.

#### EPC flow details

##### EPS attach and authentication

UE sends a NAS Attach Request via eNodeB and **S1-MME (S1AP / SCTP)** to MME. MME coordinates identity, security, and location registration with HSS over **S6a / Diameter**; subscription and APN authorization determine permitted packet-data access.

MME retrieves authentication vectors from HSS over S6a and conducts **EPS-AKA** with UE. The resulting key hierarchy supports NAS security between UE/MME and access-stratum security between UE/eNodeB.

The Hub's posture checks supplement, but do not replace, subscriber authentication.

##### PDN connection and default bearer

Typically alongside initial attach, MME selects SGW/PGW and sends a Create Session request over **S11 / GTPv2-C**; SGW forwards it over **S5 / GTPv2-C** to PGW. PGW allocates the UE's PDN address and obtains applicable policy.

MME/eNodeB establish the radio and S1 bearer resources, and S11 bearer updates convey tunnel endpoints. Attach Accept/default EPS bearer activation completes connectivity.

##### Policy and dedicated bearers

PCRF supplies policy and charging-control rules over **Gx / Diameter** to the PCEF in PGW. When authorized QoS needs a dedicated bearer, PGW initiates bearer creation along this control path:

**PGW → S5 → SGW → S11 → MME → S1-MME → eNodeB**, with NAS bearer signaling to UE.

##### IMS voice and multimedia

UE obtains IMS PDN connectivity, then performs SIP registration through P-CSCF toward the IMS core. IMS authentication/subscriber services use **Cx** between I-CSCF/S-CSCF and HSS, distinct from EPS-AKA.

P-CSCF supplies media-session requirements over **Rx / Diameter** to PCRF; Gx rules can trigger dedicated bearers for VoLTE media. SIP and media use packet bearers, not MME's signaling path.

##### User-plane forwarding and lifecycle

**UE ↔ eNodeB ↔ SGW ↔ PGW ↔ external PDN/IMS** uses LTE-Uu, **S1-U / GTP-U**, **S5 / GTP-U**, and **SGi / IP**. SGW anchors access mobility; PGW provides PDN connectivity and policy enforcement.

Handover/path-switch procedures update tunnels, and detach/PDN disconnection releases bearers and gateway state. MME, HSS, and PCRF do not forward user payload.

#### Security Hub observation and enforcement in EPC

- **Observe:** correlate authorized MME/HSS authentication events, Diameter and GTP signaling anomalies, gateway telemetry, and IMS events.
- **Enforce:** apply risk decisions through operator-supported admission and PCRF/PCEF policy integrations. Do not insert the Hub as an undocumented S1/S6a/Gx intermediary.
- **Protect interfaces:** filter and rate-limit Diameter/GTP at trust boundaries, secure transport and administrative access, segment control/user/IMS domains, and protect subscriber identifiers and key material.
- **Protect applications:** LTE radio user-plane protection is not equivalent to end-to-end application protection; apply appropriate transport/application security beyond the radio link.

### Architecture references and scope

For procedure and security detail, use the applicable releases of:

- **5GS:** 3GPP TS 23.501, 23.502, and 33.501.
- **EPC and policy control:** 3GPP TS 23.401, 23.203, and 33.401.
- **IMS:** 3GPP TS 23.228 and 33.203.

The Hub integrations above are proposal-specific and need deployment-specific threat modeling and assurance evidence.

## Zero-trust and adaptive security access

Every access request is evaluated using verified identity, device posture, requested resource, service purpose, and current risk. Grant only the minimum necessary scope and duration. Reassess access when credentials, posture, behavior, threat intelligence, or network conditions change; revoke or step up authentication when risk exceeds policy. Decisions must be explainable and logged. No device, user, network segment, or previously approved session is implicitly trusted.

The Hub should fail securely for new or elevated access when required identity or policy checks cannot be completed. Existing mission-critical sessions must follow a pre-approved, narrowly scoped degraded-mode policy rather than an unreviewed fail-open; every exception must be time-bounded, observable, and auditable.

## Cyberphysical security for AI/ML-enabled telecom

Cyberphysical security protects the combined digital and physical system: sensing, computation, communication, and control that affect real-world network equipment and services. In this proposal, that includes 4G/EPC and 5G/5GC functions, RAN and radio equipment, cloud and edge platforms, OSS/BSS and management systems, and AI/ML-enabled operations. Model recommendations and autonomous agents can change configurations, allocate resources, or influence radio and service behavior; their permissions and effects therefore need safety and security controls comparable to those for human operators.

### What is needed

- **Governance and accountability:** maintain an inventory of cyberphysical assets, owners, dependencies, safety and service criticality, and approved operating limits. Define who may approve, deploy, override, and roll back models, policies, and agent actions; retain reviewable change and decision records.
- **Secure architecture and boundaries:** map control, management, user, and safety-relevant paths across UE, RAN, core, edge/cloud, and supplier systems. Segment these domains, minimize exposed interfaces, and constrain the impact of compromised components or tenants.
- **Identity and trust:** use unique, lifecycle-managed identities for devices, network functions, workloads, models, agents, and operators. Authenticate and authorize every interaction with least privilege and purpose-bound access; verify software/model provenance and use secure boot, workload attestation, or configuration verification where supported.
- **Telemetry and observability:** correlate authorized network, system, radio, physical-condition, model, and agent-action telemetry with reliable time and asset context. Protect logs against tampering, minimize sensitive data, and monitor both technical indicators and safety/service constraints.
- **Safety, resilience, and response:** define safe operating envelopes, human oversight and emergency stop/override paths, bounded actions, and pre-approved fallback behavior. Prepare coordinated cyber and operational incident response, isolation, restoration, and evidence-preservation procedures; exercise them with network and safety owners.

### Main challenges

- **AI/ML Ops and autonomy:** models can drift, be poisoned, or behave unexpectedly under changing conditions. Automated pipelines and agents increase the speed, scale, and reach of changes, while opaque decisions and tool access can make accountability and rollback harder.
- **Mixed vendors and legacy systems:** equipment, interfaces, update practices, assurance evidence, and telemetry vary across suppliers and generations. Some fielded devices have limited cryptographic, monitoring, or remote-update capability.
- **Physical-layer dependencies:** radio propagation, spectrum conditions, antennas, synchronization, power, backhaul, and site access affect service behavior. Physical faults and environmental changes can resemble attacks, and cyber controls cannot eliminate all physical risks.
- **Mission-critical consequences:** outages or unsafe changes can affect emergency communications and public safety. Availability and rapid recovery must be balanced with authentication, containment, privacy, and operator oversight.
- **Operational complexity:** distributed edge sites, shared infrastructure, real-time constraints, data quality, and dependence on identity, time, telemetry, and model services complicate consistent policy enforcement and recovery.

### Framework design

Use layered controls and defense in depth from physical sites and radio access through transport, core, edge/cloud, AI/ML pipelines, management, and operations. Apply zero trust to users, devices, workloads, network functions, models, and agents; continuously evaluate identity, posture, context, and requested action rather than relying on network location or prior approval.

Constrain automation with narrowly scoped, time-limited permissions, action allowlists and rate limits, policy checks, independent safety constraints, and human approval for high-impact changes. Separate model development, validation, release, and production execution; protect training and inference data and record model versions, provenance, decisions, and resulting actions. Verify artifacts, configurations, and platform integrity through signatures, secure boot, or attestation where technically supported, and document assurance gaps where verification is unavailable.

Continuously monitor system and physical-layer indicators, compare observed behavior with approved baselines and safety limits, and investigate anomalies using correlated evidence. Prepare tested safe fallback modes—such as reverting to a known-good configuration, limiting automation, or requiring human control—without creating unreviewed fail-open behavior. Isolate affected components, preserve essential communications under pre-approved policy, restore known-good software and configurations, and verify service and safety conditions before resuming normal automation.

### High-level attack and failure categories

The following categories support threat modeling and defensive planning; they are not an exhaustive list or operational instructions.

| Category | Examples and potential effects |
| --- | --- |
| Radio and physical-layer interference | Jamming or harmful interference, spoofed or manipulated signals, positioning/timing deception, and exploitation of weak or misconfigured radio parameters can disrupt access, degrade quality, or mislead location and synchronization-dependent functions. |
| Physical infrastructure and environment | Unauthorized site or equipment access, tampering with antennas/cabling, power or cooling disruption, environmental damage, and compromise of exposed edge equipment can impair availability or undermine trusted measurements. |
| RAN, transport, and control signaling | Malformed or abusive signaling, protocol or configuration weaknesses, routing/backhaul disruption, and manipulation of control-plane information can cause service degradation, unauthorized state changes, or loss of connectivity. |
| Sensors, telemetry, and data integrity | Forged, replayed, missing, delayed, or biased measurements and logs can conceal faults, trigger incorrect controls, or contaminate operational and training data. |
| AI/ML pipeline and model | Training-data poisoning, model tampering or substitution, adversarial inputs, extraction or leakage, drift, and compromised dependencies can produce unsafe or misleading predictions and decisions. |
| Agents, APIs, and automation | Compromised agent identities, excessive tool permissions, prompt or context manipulation, unauthorized API actions, and unsafe feedback loops can turn a limited compromise into rapid configuration or resource changes. |
| Identity, software, and supply chain | Stolen credentials, weak key lifecycle, compromised updates or build systems, counterfeit or altered components, and unverified model/software provenance can undermine trust across vendors and domains. |
| Availability, safety, and recovery | Denial of service, cascading failures, resource exhaustion, destructive changes, and attacks on backup, failover, or recovery dependencies can interrupt mission-critical service or prevent safe restoration. |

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

## 5G control- and user-plane vulnerability review

This section consolidates the attached survey, *Investigating Security Vulnerabilities in 5G Control and User Planes: Attack Patterns and Protection Strategies*, as an additional threat-modeling reference for the proposed Security Hub. It complements the architecture and controls above; it does not replace 3GPP specifications, deployment-specific threat modeling, or validation of individual findings.

### Scope, contribution, and analytical position

The paper is a vulnerability-prioritized survey of 5G Standalone (SA) control-plane, user-plane, and cross-plane weaknesses. Its contribution is to map reported threats to 5G network functions and interfaces, distinguish legacy issues from risks amplified or introduced by service-based and virtualized architecture, compare standards coverage with deployment practice, and connect threat classes to mitigations. This architecture- and evidence-oriented framing complements work focused separately on slicing, 5G-AKA, container supply chains, or intrusion-detection algorithms; it is not an exhaustive inventory of all 5G threats or a compliance assessment.

### Review protocol and architecture map

The authors describe a PRISMA-aligned literature review covering 2020–2025. They searched IEEE Xplore, ACM Digital Library, SpringerLink, Google Scholar, NVD/CVE records, GSMA material, 3GPP security specifications/advisories, and selected conference and vendor research. Inclusion emphasized 5G architectural relevance, especially SA and plane/interface separation, and either implementation evidence or a clearly described exploitation path. General wireless studies without 5G-specific relevance, duplicate findings, and theoretical claims without an exploitation method were excluded. Reported validation spans analysis, testbeds, and commercial-network observations; evidence strength should therefore be checked per finding rather than assumed uniform.

The paper classifies exposure by the primary affected domain:

- **Control plane:** UE/gNB signaling and N1/N2, AMF/SMF/AUSF/UDM/PCF, service-based interfaces (SBI), and SMF–UPF session control over N4/PFCP.
- **User plane:** UPF forwarding, GTP-U tunnels such as N3/N9, and traffic crossing slice boundaries.
- **Cross-plane and shared infrastructure:** slice isolation, shared-resource contention and side channels, common data repositories, virtualization/orchestration, and radio/spectrum conditions that affect both signaling and data services.

The following Mermaid view recreates the paper’s reference-architecture relationships and places representative attack classes at their affected boundaries. It is a logical threat map, not a complete interface inventory or a message sequence.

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

    RadioThreat["SSB jamming / spoofing;<br/>spectrum interference"] -.-> RAN
    SignalingThreat["NGAP / registration floods;<br/>registration MitM"] -.-> AMF
    APIThreat["SBI/API abuse;<br/>identifier exposure"] -.-> CPFunctions
    PFCPThreat["PFCP association abuse"] -.-> SMF
    PFCPThreat -.-> UPF
    UserThreat["GTP-U amplification /<br/>user-traffic interception"] -.-> UPF
    SliceThreat["Inter-slice leakage /<br/>resource contention"] -.-> Slices
    ContainerThreat["Container escape /<br/>orchestration compromise"] -.-> Runtime
```

### Vulnerability classes and defensive priorities

| Area | Vulnerability patterns highlighted in the survey | Security Hub and operator focus |
| --- | --- | --- |
| Container and orchestration security | Untrusted or altered images, supply-chain compromise, excessive container privileges, runtime escapes, and exposed orchestration credentials can break workload isolation and expose network functions or hosts. | Verify image provenance and signatures; scan and patch images/runtimes; enforce least privilege, hardened orchestration RBAC, workload isolation, secrets protection, and runtime monitoring. Treat the host and cluster as part of the 5GC trust boundary. |
| Control-plane denial of service | NGAP signaling floods and registration/paging storms can consume AMF/UDM capacity; signaling may be costly to process even when rejected. | Apply signaling validation, admission controls, rate limits, overload protection, capacity monitoring, and tested recovery. Correlate N2, registration, and NF telemetry without making the Hub an inline dependency. |
| User-plane denial of service and visibility | GTP-U echo amplification can turn a compromised network element into a traffic amplifier; limited internal user-plane visibility can delay detection of flooding or anomalous forwarding. | Filter and rate-limit at user-plane boundaries, constrain spoofed traffic, monitor UPF counters/flows and N3/N9 behavior, and test DDoS handling while preserving essential traffic. |
| PFCP / N4 | Association flooding or weak peer/node validation can exhaust SMF state or enable unauthorized association and forwarding-rule changes, bridging control decisions to user-plane impact. | Authenticate and authorize SMF–UPF peers, protect N4 transport, validate node identity and state transitions, rate-limit requests, and alert on association and rule changes. Verify safeguards against the deployed release and implementation. |
| MitM and access paths | The survey discusses constrained exposure during initial registration before security activation, radio-access impersonation scenarios, and compromised untrusted non-3GPP access toward N3IWF. | Authenticate network/access endpoints using applicable 3GPP mechanisms; minimize pre-security exposure and establish security promptly; require protected, authenticated non-3GPP tunnels; monitor access transitions and anomalous radio/access behavior. Practicality depends on attacker proximity, equipment, configuration, and protocol state. |
| Synchronization, jamming, and spoofing | SSB interference/jamming can disrupt synchronization and availability; spoofed or manipulated signals and physical tampering can mislead devices or impair access. | Monitor radio conditions and synchronization anomalies, secure and inspect sites/equipment, plan resilient coverage and service fallback, and coordinate radio-layer response. Cryptographic core controls alone cannot prevent RF interference. |
| Spectrum slicing and isolation | Unauthorized spectrum use or inter-slice interference can degrade slice QoS; logical slices sharing RAN, backhaul, or compute may leak information through contention or side channels. | Enforce slice-specific identity, authorization, resource quotas, and isolation; monitor cross-slice performance and interference; assess shared hardware and side channels. Guard bands and power/resource controls trade spectral efficiency and capacity against isolation. |
| Control-plane APIs and identity | Weak SBI/API authorization or input handling can expose NF services and common data. Control-plane identifier exposure (for example, IMEI/PEI or 5G-GUTI) can enable tracking or privacy harm. | Authenticate and authorize NF/service access, restrict exposure through NEF, validate inputs, rate-limit APIs, protect data in transit and at rest, and minimize/limit identifier access and retention. |
| AKA and software-defined networking | The paper discusses literature claims about replay/session-confusion or integrity assumptions in AKA and notes software-defined control as an expanded programmable attack surface. It does not establish a single universal AKA defect or separately score SDN as a class. | Use standards-conformant AKA and key handling; review exact release, implementation, and threat assumptions before changing protocol choices. Do not create a proprietary AKA. Authenticate and authorize SDN controllers and APIs, isolate management/control channels, and audit policy changes. Validate proposed lightweight schemes formally and operationally before adoption. |

The mapping is useful for Security Hub telemetry and risk correlation: associate an alert with its NF, interface, plane, slice, asset owner, and evidence confidence. Keep enforcement at the relevant control points (for example, AMF/SMF/UPF, infrastructure policy, or operator policy systems); the Hub supplies risk context and auditable recommendations rather than silently becoming an undocumented N2, N4, or user-data intermediary.

### Criticality scoring and risk prioritization

The paper describes a semi-quantitative score combining exploit probability, impact, real-world likelihood, and CVSS-derived severity, with inputs normalized to a 0–1 scale. Its narrative formula and worked example do not fully specify a reproducible calculation. The paper also gives thresholds of critical at `R ≥ 0.7`, high at `0.5 ≤ R < 0.69`, medium at `0.3 ≤ R < 0.49`, and low below `0.3`; these ranges leave boundary gaps, and reported labels do not always match the stated thresholds (for example, a GTP-U score of 0.72 is labeled high in one table). Container risk is also classified differently across tables. Accordingly, treat its scores and labels as the authors’ screening judgments, not comparable or deployment-validated risk measurements.

The survey’s overall prioritization is still useful qualitatively:

1. **Urgent assessment:** control-plane signaling/registration floods and container-runtime or orchestration compromise, because they can affect core availability or cross NF isolation.
2. **High-impact follow-up:** PFCP association abuse, GTP-U amplification and user-plane interception, access-path MitM, AKA implementation assumptions, and inter-slice interference/isolation.
3. **Context-dependent monitoring:** SSB jamming/spoofing and control-plane identifier exposure, whose impact depends on radio conditions, exposure, and service context.

Operators should independently score each threat using local exposure, exploit evidence, service/safety impact, existing controls, and recovery capability. Priorities must reflect actual architecture, affected releases, network exposure, and mission-critical requirements rather than directly importing survey scores.

### Mitigation synthesis and implications for the Security Hub

The paper’s mitigation taxonomy spans identity/data protection, secure architecture, continuous monitoring and threat intelligence, personnel awareness, governance and collaboration, supply-chain control, and foundational cyber hygiene. For this Hub design, the immediately actionable synthesis is:

- Give first attention to NF signaling overload protections, container/runtime isolation and provenance, authenticated N4/PFCP peers, and user-plane DDoS visibility.
- Harden SBI and exposed APIs with NF identity, least-privilege authorization, input validation, rate limits, and auditable policy changes; protect subscriber data and identifiers through minimization.
- Continuously correlate control-plane events, UPF telemetry, slice/resource behavior, software inventory, and infrastructure findings, while preserving privacy and separating operational control from monitoring.
- Test mitigations for performance and availability effects—including processing, latency, resource use, and guard-band costs—and define safe fallback behavior for mission-critical services.
- Track each finding to a specific asset/interface, evidence source, control owner, remediation, and retest. Distinguish a standards gap from a deployment/configuration gap; standards coverage does not prove that a control is enabled or effective.

The survey concludes that control-plane signaling and virtualized infrastructure dominate its immediate concern, while user-plane monitoring and practical slice isolation remain under-addressed. It identifies deployment lag between standards and operational practice and expects radio/spectrum and shared-resource concerns to persist into 6G. Future work highlighted includes low-latency automated detection and response for N2/N4 floods, continuous zero-trust isolation within slices, and integration of physical-layer security. For the Security Hub, automation should be bounded, explainable, tested, and subject to operator oversight where actions could affect availability or safety.

**Source:** S. T. Aiello, B. P. Rimal, F. T. Sheldon, and Y. Wang, “Investigating Security Vulnerabilities in 5G Control and User Planes: Attack Patterns and Protection Strategies,” *Journal of Cybersecurity and Privacy*, vol. 6, no. 1, article 37, 2026. [doi:10.3390/jcp6010037](https://doi.org/10.3390/jcp6010037). The included source file is [`Security Vulnerabilities in 5G Control and User Planes.pdf`](Security%20Vulnerabilities%20in%205G%20Control%20and%20User%20Planes.pdf).

## Refrences
Considering all security specifications and standardization aligned with international standards (e.g., 3GPP, GSMA, ETSI, NIST, ISO 27001, etc.), 
best practices (e.g., defense in depth, zero trust architecture, adaptive security mechanism, Cryptographic security signature, Trusted boudaries,
hardening in multiple network elements (e.g., Minimum Baseline Security Standard (MBSS) for hardening the configuration of telecom network elements) 
and organizational security policies.

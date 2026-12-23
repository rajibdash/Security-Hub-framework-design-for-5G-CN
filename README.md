<h1 align="center">Security Hub Framework Design for 5G Core Networks</h1>

<p align="center">
  <a href="https://github.com/rajibdash/Security-Hub-framework-design-for-5G-CN/actions/workflows/ci.yml"><img src="https://github.com/rajibdash/Security-Hub-framework-design-for-5G-CN/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.10%2B-blue?logo=python&logoColor=white" alt="Python 3.10+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-GPLv3-blue" alt="License: GPL v3"></a>
  <a href="docs/README.md"><img src="https://img.shields.io/badge/docs-design%20document-informational" alt="Docs"></a>
  <a href="DELIVERY.md"><img src="https://img.shields.io/badge/status-research%20prototype-orange" alt="Status: research prototype"></a>
</p>

<p align="center"><strong>Author:</strong> Rajib Dash</p>

## Table of Contents

- [Overview](#overview)
- [Background](#background)
- [Documentation](#documentation)
- [Repository Structure](#repository-structure)
- [Reference Material](#reference-material)

## Overview

### Purpose and Scope

This repository proposes a __Network Security Hub__ for assessing and clearing devices before they access a 5G Core network. The
Hub is intended for environments such as a __Mission Critical Communication Network Hub (MCCNH)__.

__Cryptographic identification of the device or its agent__ is one input to each access decision. It adds to, and does not replace,
baseline subscriber authentication, authorization, and ongoing security monitoring.

The work covers designing and validating the system architecture, coordinating interfaces between components, planning large-scale
testing, and applying rigorous security controls to protect critical information assets.

### Operational Resilience

The network must keep teams safe and support automated processes, which raises one recurring question: are we ready for the next
outage? Readiness starts with real-time visibility, resilient and secure connectivity, and the ability to keep people and critical
operations connected when it matters most.

### AI and Cryptographic Risk

Cybersecurity experts are increasingly examining how advanced AI models could speed up vulnerability discovery and weaken existing
encryption systems.

For businesses, this makes two actions important: monitoring __cryptographic risks__ related to advanced AI models, and preparing
as early as possible for the transition to post-quantum security standards.

### RSA-2048 Risk

__For example,__ recent news reports claim that an AI breakthrough poses an immediate practical threat to __RSA-2048__. Such claims
need independent verification. RSA-2048 is used in many digital security systems, including some banking connections, website
authentication, software updates, and encrypted communications, so a practical and verified method for breaking it would have
significant implications for cybersecurity and digital infrastructure.

### Cryptographic Agility

__Cryptographic agility__ is the ability to adopt new cryptographic algorithms, and to stop using weaker or deprecated ones, without
disrupting operations. This includes changing to algorithms that were not considered at the time of deployment.

Agility can be a property of an environment, layer, system, product, or protocol. It allows the cryptographic architecture to be
maintained and improved in line with the rest of the system, which makes it an important part of the transition to post-quantum
cryptography (PQC).

### PQC Migration

Cryptographic agility and migration to PQC are both needed because frontier Super Intelligence (SI) models, developed by frontier AI
labs in the US, are contributing to mathematical research that challenges the assumptions underlying today's cryptographic security.
Some of this work is claimed to be a disruptive breakthrough. An agile system can move to PQC without a redesign if such claims prove
correct.

## Background

A Mission Critical Communications Hub serves public safety, government, and high-resilience infrastructure, so its cybersecurity
specifications follow strict telecom and cloud-native frameworks. In a modern architecture (specifically 3GPP 5G SA, which forms the
backbone of critical hubs), security is split between the distributed Radio Access Network (RAN) and the cloud-native Core Network (5GC).

The main technical specifications and security standards for both domains are outlined below.

### Core Standardization Frameworks

Before going into domain-specific rules, a cybersecurity architect should design against these foundational specifications:

- 3GPP TS 33.501: The baseline specification for 5G security architecture and procedures.
- GSMA/3GPP NESAS (Network Equipment Security Assurance Scheme): Defines security across the equipment lifecycle, secure coding practices, and independent lab level auditing for telecom hardware/software.
- O-RAN ALLIANCE WG11: Governs cybersecurity specifications specifically for Open RAN components (CU, DU, RIC), including AI/ML security.
- ETSI ISG NFV SEC: Establishes security architecture specs for virtualized network functions (VNFs/CNFs).
- NIST SP 800-207: Zero Trust Architecture concepts and logical components.

> __NOTE__: Security needs differ by layer:
>
> - **Air interface cryptography:** NEA/NIA ciphering and integrity algorithms.
> - **User plane protection:** protection up to the PDCP termination point.
> - **Fronthaul security:** IPsec, MACsec, and TLS with X.509 certificate authentication.
> - **Identity privacy:** SUCI generation, which conceals the subscriber identity.
> - **Edge isolation:** a Hardware Security Module (HSM) or Trusted Execution Environment (TEE).

## Documentation

- [Customer delivery guide](DELIVERY.md) — package contents, installation, demonstrations, and limitations.
- [Full PDF: Security Hub framework design for 5G core networks](docs/security-hub-framework-design-for-5g-core-networks.pdf) — consolidated, print-formatted documentation authored by Rajib Dash.
- [AI infusion in the 6G Core: detailed design](docs/design/6g-core-ai-infusion.md) — a detailed, diagrammed design based on the supplied 6G Core AI Infusion presentation.
- [AI agents and ML baseline implementation](docs/guides/ai-agents.md) — runnable, defensive reference code for intent, placement, governance, inference, analysis, and model training.
- The [complete design document](docs/README.md) preserves the original README prose and embedded Mermaid diagrams, including the simplified Diagram 5.
- [Security reference synthesis for the 5G Security Hub](docs/reference-synthesis.md)
- [Agentic AI identity framework: design and implementation guide](docs/design/agentic-ai-identity-framework.md)
- [Bit-flip simulation for 5G OTA waveforms: software design guide](docs/design/ota-bit-flip-simulation-design.md)
- [6G access-stratum security: detailed notes and diagrams](docs/design/6g-access-stratum-security.md)
- [Core network architectures and flows](docs/README.md#core-network-architectures-and-flows)
- [Diagram 5: 5G reference architecture with representative attack boundaries](docs/README.md#diagram-5-5g-reference-architecture-with-representative-attack-boundaries)
- [5G control- and user-plane vulnerability review](docs/README.md#5g-control--and-user-plane-vulnerability-review)

## Repository structure

```text
.
├── .github/workflows/ci.yml               # Tests, legacy demo, and delivery build
├── DELIVERY.md                            # Customer delivery guide
├── LICENSE
├── README.md
├── pyproject.toml                         # Python package and CLI metadata
├── requirements.txt                       # Dependencies of the optional legacy modules
├── docs/
│   ├── README.md                          # Complete design document and diagrams
│   ├── reference-synthesis.md             # Summary of the reference material
│   ├── security-hub-framework-design-for-5g-core-networks.pdf  # Consolidated PDF edition
│   ├── design/
│   │   ├── 6g-access-stratum-security.md      # 6G AS-security notes and diagrams
│   │   ├── 6g-core-ai-infusion.md             # AI integration architecture for the 6G Core
│   │   ├── agentic-ai-identity-framework.md   # Agent IAM design and implementation guide
│   │   ├── design-notes.md                    # Hub implementation notes
│   │   └── ota-bit-flip-simulation-design.md  # Simulation contracts and worked examples
│   └── guides/
│       └── ai-agents.md                   # AI agent and ML implementation guide
├── examples/
│   ├── normal_telemetry.jsonl
│   ├── ota_packet_scenario.json
│   └── run_simulation.py                  # Device clearance demo (legacy extra)
├── models/
│   └── ota-simulation-anomaly-v1.json
├── references/                            # Source PDFs
│   ├── industry/                          # Vendor and industry publications
│   ├── research/                          # Academic papers and surveys
│   └── standards-and-guidance/            # Standards, government and regulator guidance
├── scripts/
│   ├── build_delivery.py                  # Builds the customer delivery ZIP
│   └── build_pdf.py                       # Builds the consolidated PDF edition
├── src/
│   └── security_hub/
│       ├── models.py                      # Shared data models
│       ├── agents/                        # Governance, intent, placement, inference, analysis
│       ├── gateway/                       # 5G Core ingress gateway simulation
│       ├── ml/                            # Baseline detectors, features, and training
│       └── simulation/
│           └── ota/                       # Isolated OTA packet-model simulation
└── tests/                                 # Unit and safety-boundary tests
```

Diagrams remain alongside their explanations in the design document. No separate `diagrams/` or `assets/` folder is needed for the current files.

## Reference material

### Repository references

- [Cybersecurity specification decision (2026-01)](references/standards-and-guidance/20260217-SP-Cybersecurity-Spec-1.1-Decision-2026-01.pdf)
- [Next-Generation Security in the 6G Era: The Role of AI in Safeguarding Future Networks](references/research/Next-Generation_Security_in_the_6G_Era_The_Role_of_AI_in_Safeguarding_Future_Networks.pdf)
- [Security Vulnerabilities in 5G Control and User Planes](references/research/Security%20Vulnerabilities%20in%205G%20Control%20and%20User%20Planes.pdf)
- [Novel Zero-Trust Identity Framework for Agentic AI](references/research/Novel%20Zero-Trust%20Identity%20Framework%20for%20Agentic%20AI.pdf)

### External references

- https://github.com/core5gaBssOss/core5gaBssOss
- https://blogs.microsoft.com/blog/2026/10/19/securing-the-agentic-insider/ 
- https://www.nist.gov/cyberframework
- https://csrc.nist.gov/topics/applications/cybersecurity-framework
- https://www.capgemini.com/news/press-releases/capgemini-plays-a-key-role-in-enabling-swedens-next-generation-emergency-communications-network
- https://www.iso.org/standard/93532.html
- https://www.kosli.com/security-hub/#how-it-works
- https://www.microsoft.com/en-us/security/blog/2026/12/18/accelerating-the-transition-to-stronger-cryptography/

### Mission-critical security standards

- TS 33.180: Security of the Mission Critical (MC) service. This is the core application-layer security document covering user authentication, key management server (KMS) integration, end-to-end encryption (E2EE), and media plane protection for all MCX services.
- TS 33.179: Security of __Mission Critical Push-to-Talk (MCPTT)__ over 4G/LTE.
- TS 33.501: 3GPP Security architecture and procedures for the 5G System. This governs **network slice security**, **primary authentication (5G-AKA / EAP-TLS)**, and **air interface ciphering** that protects the mission-critical transport layer.
- TS 33.210: 3GPP Network Domain Security (NDS) for **IP-based control planes**, securing backhaul routing networks via IPsec.

### Specialized Infrastructure & Interworking Extensions

- TS 22.289 / TR 23.790: Specifications defining the **Future Railway Mobile Communication System (FRMCS)**, adapting MCX standards for high-speed transit operations.
- TS 33.129-1 / TS 33.129-2: **Security Assurance Specifications (SCAS)** ensuring the operational integrity of Lawful Interception functions within the network infrastructure.

### Management Hubs & Signaling Protocols (Stage 3)

These elements handle identity verification, dynamic group control, and application-layer signaling.

- TS 24.379: MCPTT Call Control protocol details.
- TS 24.481: Mission Critical Services Group Management architecture and signaling.
- TS 24.482: Mission Critical Services Identity Management (IdMS) authentication protocols.
- TS 24.483: Mission Critical Services Management Object (MO) frameworks.
- TS 24.484: Mission Critical Services Configuration Management protocols.

### Additional industry and AI security resources

- [Ericsson’s next-generation mission-critical networks](https://www.ericsson.com/en/industries/utilities?utm_medium=social_influencer&utm_source=int&utm_campaign=bnew_koustav_critnetw_20263010)
- [Rogue AI practical](https://www.sweet.security/agent-security/rogue-ai-agents)
- [Cheating/Lying AI agent](https://yoshuabengio.org/en/blog/why-are-ai-agents-lying-cheating-and-coordinating)
- [ARTEX AI Tool](https://blog.talosintelligence.com/artex-and-beyond/)
- [Post Quantum Cryptography materials](https://cryptography101.ca/pqc/)

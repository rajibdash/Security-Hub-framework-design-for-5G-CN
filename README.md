# Security Hub framework design for 5G core networks (draft)

This repository proposes a __Network Security Hub(like MCNH)__ for assessing and clearing devices before they access a 5G Core network. __Device/Agent cryptographic identification__ is one input to access decisions.
It does not replace baseline subscriber authentication, authorization, or ongoing security monitoring as in legacy.

## Documentation

The [complete design document](docs/README.md) preserves the original README prose and embedded Mermaid diagrams, including the simplified Diagram 5.

- [Core network architectures and flows](docs/README.md#core-network-architectures-and-flows)
- [Diagram 5: 5G reference architecture with representative attack boundaries](docs/README.md#diagram-5-5g-reference-architecture-with-representative-attack-boundaries)
- [5G control- and user-plane vulnerability review](docs/README.md#5g-control--and-user-plane-vulnerability-review)

## Repository structure

```text
.
├── README.md       # Repository overview and navigation
├── LICENSE
├── docs/
│   └── README.md   # Complete design document and embedded diagrams
└── references/     # Source PDFs
```

Diagrams remain alongside their explanations in the design document; no separate `diagrams/` or `assets/` folder is needed for the current files.

## Reference material

- [Cybersecurity specification decision (2026-01)](references/20260217-SP-Cybersecurity-Spec-1.1-Decision-2026-01.pdf)
- [Next-Generation Security in the 6G Era: The Role of AI in Safeguarding Future Networks](references/Next-Generation_Security_in_the_6G_Era_The_Role_of_AI_in_Safeguarding_Future_Networks.pdf)
- [Security Vulnerabilities in 5G Control and User Planes](references/Security%20Vulnerabilities%20in%205G%20Control%20and%20User%20Planes.pdf)
- https://github.com/prajithparan/AI-Boosted-5G-Advanced-Core-and-Charging-R19
- https://blogs.microsoft.com/blog/2026/10/19/securing-the-agentic-insider/

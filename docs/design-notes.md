# 5G Core Security Hub — Design Notes

> Draft candidate for review and possible integration into the project README; this document is not authoritative project documentation.

## Design context

5G Standalone uses a Service-Based Architecture (SBA) in which control-plane network functions (NFs) discover and invoke one another through service-based interfaces. This flexible, software-driven model makes NF identity, API authorization, and trust between services important security boundaries. A Security Hub can coordinate policy and monitoring across these boundaries, supplementing—not replacing—baseline subscriber authentication or the security controls owned by each NF.

## Core functions and security relevance

- **AMF (Access and Mobility Management Function):** coordinates registration, mobility, and access authentication; protect signaling and monitor unusual registration or mobility activity.
- **AUSF and UDM (Authentication Server Function and Unified Data Management):** support subscriber authentication and subscription data; safeguard credentials, authentication material, and access to subscriber records.
- **SMF and UPF (Session Management Function and User Plane Function):** establish sessions and forward user traffic; enforce session policy and observe relevant signaling and user-plane behavior.
- **NRF (Network Repository Function):** supports NF registration and discovery; restrict who can register or discover services and validate discovered NF identities.
- **PCF and NSSF (Policy Control Function and Network Slice Selection Function):** provide policy and slice-selection functions; protect policy changes and ensure decisions remain scoped to the intended slice.
- **NEF (Network Exposure Function):** exposes selected capabilities to external applications; apply strict client authorization, data minimization, and API controls.

## Identity, authentication, and distributed trust

5G-AKA (or EAP-AKA′ where applicable) provides subscriber authentication and derives key material for access security. Subscriber identity protection, including concealed identity use such as SUCI, should be preserved throughout authentication flows. The Hub may consume authorized authentication outcomes or events for policy and audit, but should not collect subscriber keys or raw authentication vectors.

Trust is distributed among operators, NFs, workloads, and exposed services rather than established by network location alone. Require mutual authentication on service links where supported, validate NF identity and authorization for each interaction, use least privilege, and manage certificates and keys through controlled issuance, rotation, and revocation. Continue to assess trust as identities, workloads, and policies change.

## API security and policy enforcement

Treat each service-based interface and exposed API as an explicit policy boundary. Enforce authenticated caller identity, scoped authorization, request and schema validation, and appropriate rate limits. A Hub-integrated API gateway or service-mesh policy layer can provide consistent decisions and auditing; it should complement, not bypass, the target NF's authorization checks. Record policy decisions and rejected or anomalous requests for investigation.

## Slice isolation and monitoring

Apply slice-aware policies using the relevant slice and tenant context. Isolate slice workloads and management paths, constrain permitted cross-slice communication, and monitor for policy violations or unexpected dependencies. Correlate slice-selection and session events with network and workload telemetry to help identify isolation failures.

## Continuous telemetry and response

Collect authorized, time-synchronized security events from NFs, APIs, identity services, and supporting infrastructure. Normalize and correlate events to identify abnormal signaling, unexpected NF interactions, authentication failures, API abuse, and deviations from slice or access policy. Feed findings to security logging and analytics for alerting and response, while protecting log integrity and minimizing subscriber and traffic data collected by the Hub.

## Extensibility

Keep integrations, policy rules, and telemetry mappings modular so they can evolve with 3GPP specifications, deployments, and threat patterns. Support coexistence and interworking with legacy network components where needed, and allow future integrations—such as orchestration, threat intelligence, or new analytics—without weakening core identity, authorization, and audit controls.

## Reference

- [A Systematic Analysis of 5G Networks With a Focus on 5G Core Security](../references/A_Systematic_Analysis_of_5G_Networks_With_a_Focus_.pdf)

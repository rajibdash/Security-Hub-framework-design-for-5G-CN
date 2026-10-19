# 5G Core Security Hub — Implementation Design Notes

> Draft candidate for review and possible later README integration. This is not final or authoritative project documentation.

## Purpose and placement

The Security Hub coordinates device-posture assessment, policy visibility, and security monitoring across a 5G core. It supplements—rather than replaces—subscriber authentication, authorization, and controls owned by each network function (NF). Keep it in the management/security plane, outside the user-data path; integrate through supported NF, platform, and operator-defined policy or telemetry interfaces. Hub integrations are design proposals, not standardized 3GPP interfaces.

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

## Reference

- [A Systematic Analysis of 5G Networks With a Focus on 5G Core Security](../references/A_Systematic_Analysis_of_5G_Networks_With_a_Focus_.pdf)

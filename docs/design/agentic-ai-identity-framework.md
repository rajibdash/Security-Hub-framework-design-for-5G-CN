<h1 align="center">Agentic AI Identity and Access Management: Design and Implementation Guide</h1>

> **Status:** Design synthesis for the proposed 5G Security Hub. This document interprets the attached research paper for implementation planning; it is not a standards specification, a compliance claim, or evidence that the paper's proposed components are production-ready.

## 1. Purpose and executive summary

The paper proposes an identity and access-management (IAM) framework for autonomous agents that cooperate in multi-agent systems (MAS). It argues that identities and permissions designed for people, static service accounts, or a single long-lived client do not adequately capture short-lived agent instances, delegated authority, changing task context, tool access, or cross-agent accountability.

Its main design ideas are:

1. Give each agent instance a cryptographically verifiable identity, with credentials describing its role, capabilities, provenance, lifecycle, and security properties.
2. Discover agents and tools by capability and protocol, and verify discovery records rather than trusting a name or endpoint alone.
3. Evaluate each request using identity, verified claims, resource sensitivity, requested action, and current context; grant narrow, short-lived, task-specific access.
4. Enforce decisions at protocol-aware gateways or the resource-owning service, and coordinate session status and revocation across protocols.
5. Produce attributable, integrity-protected audit events; monitor deviations from declared scope and use a defined incident process to revoke credentials, identities, or sessions.

For this repository, the framework should be an **additional identity/posture and policy signal** for agents and workloads that interact with the 5G environment. It must not replace 3GPP subscriber authentication, network-function authentication, service authorization, or device security controls. The Security Hub should remain in the security/management plane, outside the user-data path. Actual integrations with AMF, PCF, NEF, NRF, or operator platforms must use supported deployment interfaces; the paper does not define standardized 3GPP interfaces for its Agent Naming Service (ANS), policy engine, or cross-protocol session layer.

## 2. Scope, assumptions, and non-goals

### In scope

- Agent and tool identity lifecycle, including persistent, ephemeral, forked, and delegated agents.
- Capability-aware discovery, credential verification, fine-grained authorization, session tracking, revocation, audit, and monitoring.
- Deployment choices and an incremental implementation path relevant to a 5G Core Security Hub.

### Out of scope

- Replacing 5G-AKA, EAP-AKA', SUCI protection, SIM/eSIM credential handling, or 3GPP Network Function (NF) authentication.
- Treating a DID, Verifiable Credential (VC), model identity, device certificate, or agent reputation as proof that an agent is safe or that its output is correct.
- Sending user-plane packets through the Hub, inspecting application payloads by default, or making the Hub the sole availability dependency for registration and session establishment.
- Treating the paper's ANS, Agent Enforcement Middleware (AEM), Session Authority (SA), Session State Synchronizer (SSS), example payloads, or policy snippets as standardized APIs or ready-to-deploy products.

Assume agents can be buggy, manipulated, compromised, duplicated, or induced to misuse otherwise valid tools. Treat agent-generated identity claims and discovery results as untrusted until cryptographically and policy-verified. Keep an accountable human or organization responsible for each agent deployment and its delegated authority.

## 3. Architecture and placement in a 5G environment

The IAM framework is best implemented as a logically separate service plane. Enforcement belongs at the API, tool, workload, or NF control point that owns the requested operation. The Hub coordinates trust, policy input, risk signals, and audit; it is not a universal inline proxy.

The framework is shown in three views. "Security Hub" always means the security and management plane.

**Discovery and identity:**

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart TB
    accTitle: Agent discovery and identity
    Agent["Agent instance"]

    subgraph TrustServices["#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;Identity and trust services"]
        ANS["Capability<br/>discovery service"]
        Issuer["Credential issuer /<br/>trust registry"]
        Resolver["DID resolver /<br/>identity registry"]
    end

    Gateway["Agent protocol / API gateway<br/>AEM adapter"]

    Agent <-. "capability query /<br/>signed discovery result" .-> ANS
    Agent -. "present verifiable<br/>claims" .-> Issuer
    Resolver -. "resolve identity<br/>and keys" .-> Gateway
```

**Request and enforcement path:**

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart TB
    accTitle: Agent request and enforcement path
    subgraph AgentZone["Agent and workload zone"]
        Agent["Agent instance"]
        Tool["Tool or service client"]
        Agent --> Tool
    end

    subgraph Enforce["Resource-owning enforcement points"]
        Gateway["Agent protocol / API gateway<br/>AEM adapter"]
        Resource["Tool, API, or service"]
        Gateway --> Resource
    end

    subgraph Hub["Security Hub"]
        PDP["Policy decision point"]
        Audit["Protected audit<br/>and telemetry"]
        PDP --> Audit
    end

    Agent -->|"request +<br/>identity proof"| Gateway
    Gateway -->|"authorization<br/>request"| PDP
    Gateway -->|"decision outcome<br/>and event"| Audit
```

**Policy context, sessions, and revocation:**

```mermaid
%%{init: {"layout": "dagre"}}%%
flowchart TB
    accTitle: Policy context, sessions, and revocation in the Security Hub
    subgraph FiveGC["5G Core and operator platform"]
        NF["5GC NFs / supported<br/>policy hooks"]
        Platform["Orchestration<br/>and attestation"]
    end

    subgraph Hub["#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;#emsp;Security Hub"]
        PIP["Policy information<br/>points"]
        PAP["Policy<br/>administration"]
        PDP["Policy decision point"]
        SA["Session authority"]
        SSS["Session state<br/>and revocation"]
        Audit["Protected audit<br/>and telemetry"]
        PIP --> PDP
        PAP --> PDP
        PDP --> SA
        PDP --> Audit
        SA <--> SSS
    end

    subgraph TrustServices["Identity and trust services"]
        Issuer["Credential issuer /<br/>trust registry"]
    end

    Gateway["Agent protocol / API gateway<br/>AEM adapter"]

    NF -. "authorized events /<br/>policy context" .-> PIP
    Platform -. "attestation and<br/>workload context" .-> PIP
    Issuer -. "credential status /<br/>trust" .-> PIP
    SSS -. "session status /<br/>revocation" .-> Gateway
```

**Boundary rules:**

- Subscriber identity and agent identity are separate namespaces and security functions. An agent identity can be associated with an operator-controlled device or workload reference, but must not be used as a substitute for SUPI/SUCI-based procedures or subscriber authentication.
- The Hub's 5GC feeds are authorized, minimized control-plane or platform events. Do not collect authentication vectors, private keys, raw credentials, or unrestricted subscriber identifiers.
- User traffic continues over the normal RAN/UPF/data-network path. Hub outage must not silently bypass NF-local checks or create an unintended user-plane dependency.
- Dotted links in the diagram represent proposed, operator-defined integrations. Validate each against the actual 3GPP release, vendor capability, and operator architecture.

## 4. Logical components and responsibilities

| Component | Responsibility | Design constraints |
| --- | --- | --- |
| Agent identity registry and resolver | Resolve an agent identifier to its verification keys, controller, status, and minimal profile. | Authenticate resolvers; validate signatures, key purpose, version, and status; bound cache lifetimes; avoid mutable name-to-key trust. |
| Credential issuer and trust registry | Issue and validate signed role, capability, provenance, compliance, or posture claims; define trusted issuers by claim type. | Separate issuer authority by claim; validate expiry and revocation; keep issuer trust policy explicit and reviewable. |
| Agent Naming Service (ANS) | Find candidate agents/tools by capability, protocol, version, provider, and required attestations. | Treat results as candidates, not authorization. Sign or otherwise integrity-protect responses; authenticate callers; constrain endpoint schemes and destinations. |
| Policy Administration Point (PAP) | Author, review, version, test, approve, and roll back policy. | Require separation of duties and auditable change control; maintain policy test fixtures and explicit default-deny behavior. |
| Policy Information Point (PIP) | Gather request context: verified identity/claims, resource classification, action, task, slice/tenant, risk, and environment. | Validate source and freshness; minimize attributes; fail explicitly when mandatory evidence is missing or stale. |
| Policy Decision Point (PDP) | Evaluate a request and return a scoped allow/deny/step-up decision with policy version, reason code, and expiry. | Be deterministic for the same verified inputs and policy; deny by default; avoid embedding model-generated decisions as authority. |
| Enforcement adapter / AEM | Authenticate the caller, validate the request, obtain or verify a decision, bind it to the request, and enforce at the owning gateway/service. | Integrate per protocol; verify audience, action, resource, time, replay protections, and current session status; retain local NF checks. |
| Session Authority (SA) | Coordinate global session lifecycle, policy changes, and revocation actions. | Logically centralized authority may be deployed redundantly; authenticate administrative operations and protect emergency controls. |
| Session State Synchronizer (SSS) | Distribute or serve current session, credential, and agent status to enforcement adapters. | Define consistency, propagation, cache, outage, and recovery guarantees. A cached allow must not outlive its explicit expiry policy. |
| Audit, monitoring, and response | Correlate authorization, discovery, tool-use, identity, platform, and 5GC events; raise alerts and support response. | Protect integrity and confidentiality; synchronize clocks; restrict access; use defined retention; separate detections from enforcement authority. |

## 5. Agent identity and credential model

### 5.1 Identity levels

Distinguish at least these entities in the data model and logs:

- **Controller/deployer:** accountable organization or human principal that creates, configures, and governs the agent.
- **Agent definition:** approved software/model configuration and declared purpose, capabilities, allowed protocols, and dependencies.
- **Agent instance:** one runtime execution with a unique, attributable identity and lifecycle. A cloned or forked process is a distinct instance, not an alias of its parent.
- **Delegation/task:** a bounded grant that links a parent/workflow to a child agent and identifies the task, permitted resources/actions, and expiry.
- **Tool/resource:** the independently identified API, service, tool, or NF control surface that owns the operation and enforces authorization.

A long-lived logical agent may have a stable identifier, but each runtime should still have an instance/session identifier. This supports key rotation, containment, parallel runs, and attribution without conflating every execution with one persistent credential.

### 5.2 Identity profile

Keep stable, minimally identifying attributes in the identity profile, and keep changing or task-specific claims in signed credentials or runtime context. A profile may reference:

- Opaque agent and instance identifiers, controller/deployer, lifecycle status, and creation/expiry timestamps.
- Versioned software/model artifact references and verified build or deployment attestations.
- Declared purpose, behavior scope, permitted protocol families, and allowed tool/resource identifiers.
- Provenance relationships (for example, spawned-by or derived-from), represented as verifiable claims rather than implicit inherited rights.
- Public verification methods and service references with key usage and rotation information.

Do not put secrets, private prompts, raw model weights, user content, SUPI/SUCI, or sensitive personal data into a publicly resolvable identifier document. Avoid embedding mutable authorization decisions or reputation scores as facts in a stable identity record.

### 5.3 Verifiable credentials and trust

Candidate claim types include controller/ownership, workload or software provenance, task capability, role, compliance evidence, and delegated authority. For each type, specify its authoritative issuer, subject binding, schema/version, validity interval, revocation/status mechanism, intended audience, and verification policy.

A credential is evidence for a policy input, not a bearer permission by itself. Authorization must also bind the request to the actual subject instance, target resource, action, task/job, and validity window. Verify signatures and issuer trust, subject binding, status/revocation, expiry, audience, and any challenge or nonce required to prevent replay. Use proof-of-possession or a protected channel where the deployment requires it; do not rely on a copied bearer token as proof of the calling agent.

DIDs, W3C VCs, selective disclosure, and zero-knowledge proofs (ZKPs) are options discussed by the paper. Select interoperable, currently supported profiles only after evaluating ecosystem support, cryptographic agility, privacy leakage, revocation behavior, and operational cost. Do not introduce a public distributed ledger as a default dependency. For an internal 5G/operator deployment, existing PKI, workload identity, hardware-backed keys, and an operator trust registry may be the simpler first implementation.

### 5.4 Key and identity lifecycle

- Create an identity only through an authenticated, authorized deployment workflow; bind it to a controller and approved artifact/configuration.
- Protect signing keys in a KMS, HSM, TPM, secure element, or platform workload-identity mechanism appropriate to the agent runtime. Separate agent keys from subscriber and NF keys.
- Rotate keys and update verification metadata with overlap and rollback procedures. Treat a model/software change as a new attestation event; re-evaluate claims that depend on the artifact.
- Use distinct, short-lived identities or credentials for ephemeral tasks and cloned agents. Record parent-child provenance, but do not inherit all parent permissions automatically.
- On compromise or decommissioning, suspend or revoke the affected instance, relevant credentials, sessions, and discovery entries. Preserve the audit evidence needed for investigation according to retention policy.

## 6. Capability discovery and trust establishment

The paper's ANS is conceptually similar to a capability-aware service catalog: a caller asks for a function, protocol, version range, provider/trust requirements, and availability, and receives candidate service identities and endpoints.

A safe discovery and connection flow is:

1. Authenticate the querying agent and authorize access to the discovery namespace.
2. Validate query syntax, permitted capability vocabulary, requested protocol/version, and any tenant or slice constraints.
3. Return only eligible candidate records, including a stable identity, approved endpoint, protocol/version, minimal capability claims, and record signature/integrity proof.
4. Have the caller validate the result and independently resolve the candidate identity and claims.
5. Establish a mutually authenticated channel to the returned endpoint, then authorize the specific requested operation at the resource-owning enforcement point.
6. Record query, result identity/version, selected candidate, verification outcome, and subsequent decision with privacy-appropriate identifiers.

Discovery is not an authorization decision. A malicious or compromised registry can redirect an agent even when the eventual target has a valid identity; protect registry administration, namespace ownership, record updates, and resolver integrity. Do not let a discovery result authorize arbitrary URLs or destinations. Enforce endpoint allowlists, safe protocol schemes, DNS/IP policy, egress controls, and tenant boundaries as appropriate to the deployment.

## 7. Runtime authorization and delegation

### 7.1 Request decision inputs

A PDP should evaluate a structured request containing, at minimum:

| Input | Examples | Verification requirement |
| --- | --- | --- |
| Subject | Agent instance ID, controller, verified credentials, identity status | Resolve identity; check key, issuer, subject, validity, and revocation. |
| Requested operation | Tool/API/NF operation and parameters classification | Normalize to a stable action vocabulary; reject unknown or ambiguous actions. |
| Resource | Resource identity, owner, data classification, tenant/slice | Obtain from trusted resource metadata, not solely from agent input. |
| Delegation/task | Parent workflow, child identity, job ID, approved scope, deadline | Verify chain, issuer, parent authority, and non-expansion of privilege. |
| Context | Time, source workload, environment, risk, approval, recent status | Authenticate source and enforce freshness; define behavior for missing inputs. |
| Session | Session ID, status, binding to caller and protocol, expiry | Consult authoritative/current status within the defined consistency budget. |

Use attribute- or policy-based authorization for fine-grained decisions, but keep the policy vocabulary small and testable. A deny-by-default policy should require every relevant condition explicitly. Example conditions include verified instance identity, trusted issuer for the specific capability, permitted tool/resource, exact action, task binding, resource sensitivity, current posture, valid session, and a time limit. Do not use a generic role or agent reputation as the sole gate for a sensitive operation.

### 7.2 Just-in-time grants

For ephemeral tasks, issue a narrow grant only after the parent/workflow has been authorized to delegate the specific action. Bind it to:

- One agent instance and one authenticated resource/tool audience.
- A small set of explicit actions and resources, ideally one job or data handle.
- A short validity interval and unique grant/session identifier.
- The delegating workflow/controller and a traceable parent-child relationship.
- Any required approval, device/workload posture, tenant, slice, or environmental constraints.

The child may delegate further only if an explicit policy permits it; each downstream grant must be no broader or longer-lived than the authority from which it derives. Avoid open-ended scopes, implicit owner inheritance, reusable long-lived tool tokens, and grants that identify only a protocol rather than a specific resource audience.

### 7.3 Decision output and enforcement

Return a typed decision such as `allow`, `deny`, or `step_up`, plus a stable reason code, policy/version reference, obligation list, and expiry. Enforce the decision at the gateway/resource that understands the protocol and owns the operation. Bind the decision to the exact request and reject replay, altered parameters, audience mismatch, expired grants, unknown policy versions, or stale session state.

The paper's AEM concept is best implemented as protocol-specific middleware or a gateway plugin with a shared authorization contract. It must not become a generic bypass around NF-local authorization, 3GPP SBI security, NEF exposure controls, or platform admission controls.

## 8. Cross-protocol sessions, revocation, and failure behavior

A globally coordinated session layer addresses a real operational gap: credential or identity revocation is incomplete if protocol gateways continue to honor cached sessions. Model the relationship between the global agent/task session and each protocol-local session explicitly. Define a consistent state machine, for example `ACTIVE`, `RESTRICTED`, `REVOKED`, `EXPIRED`, and `CLOSED`, with allowed transitions, timestamps, actor, and reason.

A revocation path should:

1. Accept an authenticated request from an authorized operator, issuer, detector workflow, or policy process.
2. Validate the target, scope, justification, and approval requirements; support emergency containment with separately audited break-glass authorization.
3. Change authoritative session/credential/identity state and publish a versioned event.
4. Notify adapters and require them to check current status before sensitive operations; make push notification an optimization, not the only control.
5. Terminate local sessions and reject new requests within a measured propagation objective.
6. Record acknowledgements, failures, lagging adapters, and any compensating action; alert if a required enforcement point did not converge.

Specify revocation Service Level Objectives (SLOs), state-store consistency, cache TTLs, retry/backoff, idempotency, and recovery behavior. A stale cached `allow` must never be treated as indefinitely valid. During an IAM/Hub outage, choose behavior by operation criticality: high-risk privileged actions should fail closed or require an explicitly pre-approved bounded fallback; safety- or mission-critical network operation must retain its independent 3GPP and NF-local protections. Any degraded mode must be explicit, bounded, monitored, and tested—not a silent default allow.

## 9. Integration with the 5G Security Hub

| 5G/operator surface | Useful context | Safe integration pattern and boundary |
| --- | --- | --- |
| Device, UE, and on-device agent | Device certificate/posture/attestation references, agent instance, approved app/workload | Treat agent/device evidence as supplementary risk context. Keep it separate from subscriber authentication, SIM credentials, and SUCI handling. |
| AMF and access procedures | Registration/mobility outcomes and authorized identity references | Consume only supported, authorized outcomes or events. Do not insert an unstandardized DID/VC step into 5G-AKA or make the Hub an authentication-vector processor. |
| AUSF / UDM | Subscriber-authentication outcome or minimum necessary attributes, where the operator authorizes sharing | Never ingest subscriber secrets or vectors. Preserve existing subscriber-data access controls and minimization. |
| PCF / SMF / NSSF | Session and policy context, slice/tenant context, applicable policy result | Use operator/vendor-supported hooks or APIs. Treat Hub risk as an input to an owning policy function, not a replacement for its policy authority. Test latency, precedence, failure behavior, and slice isolation. |
| NRF and SBI | NF identity, registration/discovery events, authorized service metadata | Keep NF identity and authorization distinct from agent identity. Observe supported events; preserve 3GPP SBI peer authentication and authorization. |
| NEF, API gateway, and agent/tool gateway | External-client identity, request, schema, capability, policy result | Prefer these resource-owning API boundaries for agent enforcement: authenticate, authorize, validate schema, rate-limit, and log there. Preserve NEF exposure policy. |
| UPF and user plane | Authorized aggregate counters or selected security events | Use minimized telemetry or existing monitoring. Do not route user traffic through the Hub or default to payload inspection. |
| Cloud-native platform/orchestrator | Workload identity, signed image/build provenance, runtime attestation, lifecycle events | Bind runtime evidence to agent instances where feasible; restrict operator/admin access and isolate Hub services from workloads. |

Every integration needs an owner, supported interface/version, data contract, trust model, failure mode, latency budget, and conformance test. The paper's example references to MCP, A2A, ACP, DIDs, and VCs are illustrative and evolve independently; implement explicit adapters against the versions actually deployed.

## 10. Audit, telemetry, anomaly detection, and incident response

### 10.1 Audit record

For each authorization or sensitive action, record only what is needed to reconstruct and verify the decision:

- Event ID, trusted timestamp, decision ID, outcome, reason code, policy ID/version, and enforcement point.
- Pseudonymous subject instance, controller/parent reference where necessary, target resource, action, task/session ID, and protocol version.
- Credential identifiers or cryptographic references, issuer and verification/status outcome, not full credentials or private keys.
- Relevant minimized context, input/response hashes when useful, and correlation IDs for discovery and downstream tool calls.
- Administrative changes, session revocation events, adapter acknowledgements, and integrity/signature information.

Protect logs with access control, encryption, integrity checks or append-only/WORM storage, clock synchronization, retention/deletion rules, and monitored export. A signature supports integrity and attribution only to the extent that key custody, time, verifier behavior, and controller accountability are sound; it does not prove that the agent's reasoning was correct. Avoid logging prompts, raw tool payloads, personal data, secrets, or complete credentials by default.

### 10.2 Monitoring signals

Useful signals include actions outside declared capability, unusual discovery queries, use of an unexpected protocol/tool, escalating or repeated JIT requests, newly observed collaborators, invalid/untrusted credential issuers, abnormal volume or timing, parent-child delegation anomalies, posture changes, and discrepancies between image/model attestation and registered profile. Combine identity-aware events with 5GC, platform, API, and security telemetry using approved correlation keys.

Use analytics to prioritize human review or trigger bounded policy re-evaluation. A risk score or model-generated anomaly is not a cryptographic fact; define false-positive handling, explainability, bias checks, and limits on automatic containment. Apply stricter or step-up policies to high-impact actions, and preserve a safe rollback path.

### 10.3 Incident response

Playbooks should support progressively broader containment: revoke a single task grant; terminate a local or global session; suspend one agent instance; revoke a compromised key or credential; disable an agent definition/controller; quarantine a tool endpoint; or suspend a discovery record/namespace. Record the decision-maker, evidence, approval, scope, propagation status, and recovery criteria. Include forensics to identify parent agents, credentials, tools, resources, and downstream sessions without retaining excessive sensitive payloads.

## 11. Threats and design controls

| Threat | Primary controls | Residual concern / test |
| --- | --- | --- |
| Agent impersonation, cloned instance, stolen key | Hardware/platform-backed keys where available; instance-bound proof; key rotation; artifact and workload attestation; rapid suspension | Test clone behavior, concurrent use, key theft, recovery and re-enrollment. |
| Forged, expired, replayed, or overbroad credential | Issuer allowlist by claim; signature/status/subject/audience validation; nonce or proof-of-possession; narrow expiry and scope | Test stale status caches, replay across resources, claim confusion, and format/version downgrade. |
| Delegation/privilege escalation through agent chain | Explicit parent-child/task grants; authority ceiling; no implicit permission inheritance; hop/depth limits where appropriate; auditable chain | Test confused-deputy cases and verify child grants cannot exceed parent scope or expiry. |
| ANS poisoning, namespace takeover, malicious endpoint | Strong registry administration, signed records, ownership/change controls, resolver integrity, endpoint allowlists and egress policy | Test stale/cached records, DNS changes, compromised registrar, and malicious protocol metadata. |
| Compromised issuer, resolver, PDP, policy store, or signing infrastructure | Segmentation, least privilege, protected keys, independent trust roots, policy review, signed change records, recovery procedures | Model correlated compromise; test emergency key and policy rotation. |
| Revocation or session-state propagation lag | Versioned state, bounded cache TTL, push plus pull/check-before-sensitive-action, adapter health and acknowledgement | Measure worst-case enforcement latency during network partitions and overload. |
| Hub/SA/SSS denial of service or outage | Redundancy, capacity limits, rate limiting, backpressure, dependency isolation, explicit per-operation fallback | Demonstrate that Hub outage does not disrupt baseline 5G subscriber auth or user-plane forwarding. |
| Telemetry tampering, privacy leakage, or surveillance | Minimized fields, protected storage/export, integrity verification, access purpose and retention controls | Test role boundaries, deletion, clock drift, alert export, and incident access audit. |
| Reputation/attestation bias or unreliable model risk score | Treat reputation as advisory; verify provenance; human review and appeal; monitor bias and false positives | Test drift, poisoning, correlated false reports, and impact on legitimate agents. |
| Cross-protocol enforcement gap | Per-protocol adapters, common decision contract, conformance suite, inventory of active sessions and endpoints | Test every protocol path and confirm local sessions actually terminate on global revoke. |
| Supply-chain or runtime compromise | Signed builds/images, SBOM/provenance, admission/runtime controls, least privilege, vulnerability response | Re-attest after change; test compromised dependency and rollback. |

## 12. Deployment model and operational decisions

The paper compares centralized, decentralized, and federated models and notes hybrid combinations. A pragmatic starting point for an operator-controlled 5G Security Hub is usually **centrally governed within one administrative domain**, with explicit federation at selected boundaries if partner-agent use cases require it:

- Central control simplifies issuer accreditation, policy ownership, audit, incident response, and latency in a single operator domain, but creates a high-value service and potential single point of failure.
- Federation can preserve local ownership while enabling partner discovery and verification, but requires common claim profiles, trust lists, namespace and dispute governance, interoperability testing, and clear responsibility for revocation.
- Decentralized registries or ledgers add governance, privacy, performance, and recovery complexity. Use them only when a specific trust requirement justifies the trade-off; do not assume decentralization itself establishes trust or availability.
- Hybrid deployments can keep internal identity, policy, and session operations local while exchanging a constrained set of signed claims and discovery records with trusted domains.

Separate management/admin interfaces from agent-facing request paths. Apply mTLS or equivalent service authentication, workload identity, network segmentation, RBAC/ABAC, secret rotation, resource quotas, backup/restore, vulnerability management, signed deployment artifacts, and independent monitoring to Hub components. Deploy redundant PDP/SSS instances across failure domains, but avoid unbounded synchronous dependencies in latency-sensitive NF procedures.

Define data retention, permitted uses, key custody, issuer accreditation, identity/name disputes, credential schema changes, policy approval, emergency override, incident disclosure, audit access, and decommissioning responsibilities before onboarding agents. Assess privacy and potential bias in credentialing and behavioral monitoring.

## 13. Incremental implementation plan

### Phase 0: Architecture and inventory

- Inventory agent runtimes, controllers, tools/APIs, NF/platform integration points, protocols, data sensitivity, tenants/slices, and existing identity providers.
- Map each requested action to its resource owner and current enforcement point; identify unsupported or non-standard 5GC interfaces.
- Define threat model, mission-critical latency/availability constraints, data classifications, accountable owners, and explicit non-goals.

### Phase 1: Internal identity and audit foundation

- Choose a first-party agent-instance identity mechanism compatible with the platform's existing PKI/workload identity and key management.
- Establish enrollment, controller binding, artifact provenance, key rotation, suspension, and decommissioning workflows.
- Create a versioned event and authorization-request schema; centralize protected audit events without collecting secrets or full prompts.

### Phase 2: Policy enforcement at one resource boundary

- Select one low-risk, bounded agent-to-tool/API use case and its resource-owning gateway.
- Implement deny-by-default policy evaluation, explicit issuer trust, exact audience/action/resource binding, short-lived task grants, and protocol-specific enforcement.
- Add positive, negative, expired, revoked, replay, altered-resource, untrusted-issuer, and policy-outage tests before broader onboarding.

### Phase 3: Discovery and cross-protocol lifecycle

- Add capability discovery only for registered, authorized namespaces and verified endpoints.
- Add a second protocol adapter only after the common decision contract and first adapter's conformance tests are stable.
- Implement session state, revocation propagation, adapter acknowledgements, measured SLOs, and recovery playbooks before claiming global logout.

### Phase 4: 5GC and federation integration

- Integrate only supported, operator-authorized 5GC or orchestration events. Preserve the existing subscriber, NF, SBI, NEF, and platform enforcement controls.
- Validate latency, throughput, slice isolation, failure handling, privacy, and service continuity in representative staging environments.
- Introduce partner federation, additional credential profiles, selective disclosure, or ZKPs only against concrete use cases and interoperable profiles.

At each phase, maintain an implementation-to-requirement matrix with owner, source/version, evidence, test, exception, remediation, and retest date. Do not describe a proposed control or crosswalk as certification.

## 14. Validation and success measures

Measure behavior against explicit service-level objectives rather than relying on feature presence. Candidate measures from the paper and implementation concerns include:

- Authentication success and failure rates by agent class, protocol, and failure reason.
- Authorization decision latency (p50/p95/p99), availability, error rate, and policy-evaluation consistency.
- Enforcement accuracy from labeled allow/deny test cases, including cross-protocol and resource-boundary coverage.
- Credential and global-session revocation propagation time, convergence rate, and number of stale adapters.
- Discovery success, invalid-record rejection, endpoint validation failures, and stale-result handling.
- Audit integrity verification rate, event completeness, clock skew, retention compliance, and access-review findings.
- Anomaly detection precision/recall and time to triage/containment, reported with false-positive burden and human review outcomes.
- Hub-induced impact on 5GC control-plane latency, resource consumption, availability, and mission-critical service continuity.

Test normal and degraded operation: concurrent agent creation, bursts of discovery/authentication, large status lists, dependency outages, clock skew, partitioned state stores, policy rollback, key compromise, adapter upgrade, and disaster recovery. Verify that controls fail in the documented manner and that monitoring detects divergence.

## 15. Standards, maturity, and interpretation

The paper proposes an architecture using DIDs, VCs, ZKPs, capability-based discovery, dynamic access control, and global session coordination. These components should be evaluated against current standards and implementation profiles before adoption. OAuth 2.0, OIDC, SAML, PKI, or workload identity may remain appropriate for constrained cases and bootstrap; the design should integrate with existing controls instead of replacing them without a tested need.

The paper is an arXiv preprint (version 1, dated May 25, 2025). Its example ANS schema, credential structures, protocol payloads, MAESTRO threat mapping, and cross-protocol session mechanism are conceptual proposals. They are not 3GPP, W3C, IETF, MCP, or A2A normative requirements merely because those technologies are discussed. Confirm standards status, deployed protocol versions, cryptographic requirements, and legal obligations with their current authoritative sources.

For repository-level 5G context, read this guide alongside the [main 5G Security Hub design](../README.md), [implementation notes](design-notes.md), and [reference synthesis](../reference-synthesis.md). The Hub remains supplementary to subscriber authentication, NF security, and service authorization.

## Source

Ken Huang et al., [“A Novel Zero-Trust Identity Framework for Agentic AI: Decentralized Authentication and Fine-Grained Access Control”](../../references/research/Novel%20Zero-Trust%20Identity%20Framework%20for%20Agentic%20AI.pdf), arXiv:2505.19301v1, May 25, 2025. [arXiv record](https://arxiv.org/abs/2505.19301).

<h1 align="center">AI infusion in the 6G Core: Detailed design</h1>

## Purpose and status

This design note translates the supplied **6G Core AI Infusion: Coexistence of AI within Network Functions and a Separate AI Subsystem** presentation into a core-network-oriented architecture and operating model. It covers the presentation's seven sections, common capabilities, diagrams, tables, recommendations, cited contribution records, and acronyms. The source PDF is in [`references/industry/6G Core AI Infusion.pdf`](../../references/industry/6G%20Core%20AI%20Infusion.pdf).

**Status and scope.** The source is a proposal for discussion of Key Issue (KI) 18 in the 3GPP Release 20 6G System architecture study, not a normative 3GPP specification. Solution Variants (SVs) 18.1 and 18.3 are the study's integrated and separate-domain arrangements. A sidecar is an implementation choice proposed in the presentation, not an entity defined by the study. The diagrams below retain the source's generic terms—such as *connectivity NF*—rather than assigning unsubstantiated standardized NF names or inventing interfaces. The source describes an AI domain logically within the overall 6G Core while separate from its packet-switched (PS) domain.

The presentation states that, as of November 2026, the latest listed draft is TR 23.801-01 V0.10.0, uploaded 29 October 2026. Treat that version/date as the source's snapshot, not as a claim about a later live 3GPP status.

## Executive design summary

The proposed 6G Core supports two coexisting placements:

1. **AI integrated with, or closely associated with, an NF** for a decision with a short procedural deadline that depends on the NF's current state. The NF retains authoritative state, validates the AI result against its procedures and operator policy, and executes the network action.
2. **A separate, operator-managed logical AI subsystem** for longer observation, broader network analysis, model training and evaluation, policy preparation, and coordination across NFs. A translator maps relevant AI-domain requests to services exposed by connectivity NFs.

Both arrangements share context, model, policy, capability access, monitoring, intent handling, and feedback concepts through defined exchanges. The task properties and operator policy determine placement. Training and broad coordination may be central/shared while inference and execution remain close to the responsible NF.

```mermaid
flowchart LR
    AF[Application function] --> ENTRY
    ENTRY --> INTENT[Intent handling and coordination]
    INTENT --> ACTION[Intent fulfilment / NF service invocation]
    UE[UE] --> ENTRY[Intent entry and transport]

    subgraph CORE[6G Core]
      subgraph AID[Separate logical AI subsystem]
        ENTRY
        INTENT
        TRAIN[Network analysis, model training and evaluation]
        POLICY[Policy preparation and objective coordination]
        TRANS[Translator function]
        INTENT --> TRANS
        TRAIN --> INTENT
        POLICY --> INTENT
      end
      subgraph PSD[PS domain / connectivity functions]
        NF1[Connectivity NF]
        NF2[Connectivity NF]
        NEF[Enhanced NEF / closed-loop exposure]
      end
      subgraph LOCAL["NF-associated AI;<br/>embedded, sidecar<br/>or nearby service"]
        LAI[Local inference]
      end
      NF2 --> NEF
      NF1 <--> LAI
      NF1 -. outcomes and context .-> TRAIN
      TRANS -->|NF services and monitoring requests| NF2
      NEF -. closed-loop feedback .-> INTENT
      TRANS -->|NF services and monitoring requests| NF1
      NF2 -. outcomes and context .-> TRAIN
      NF2 <--> LAI
      TRAIN -. versioned models, policies and operating parameters .-> LAI
      NF1 --> NEF
    end

    classDef proposed fill:#f2efff,stroke:#6550c8,color:#201b45;
    class AID,LOCAL proposed;
```

The flowchart is a functional blueprint, not a protocol-level interface specification. Dashed paths indicate feedback or lifecycle exchange, not a mandated transport.

## 1. Basis in the 3GPP study

### Study context and provenance

The presentation frames the architecture as a proposal for KI 18 of the 3GPP Release 20 study **TR 23.801-01, Study on Architecture for 6G System; Stage 2**. It cites two SA2 meeting records: SA2#175 (May 2026) and SA2#176 (August 2026). Its main architectural focus is SV 18.1 (AI integrated with core functions) and SV 18.3 (a separate AI domain within the 6G Core). The sidecar proposal is an implementation pattern within this broader discussion.

The source's study-lineage is summarized below. The common topics—intent handling, coordination among functions, and AI capability placement—are mapped onto a proposed coexistence architecture.

```mermaid
flowchart LR
    STUDY[3GPP SA2 Release 20 study<br/>TR 23.801-01 draft] --> KI[Key Issue 18<br/>AI for the 6G architecture]
    KI --> SV181[SV 18.1<br/>AI integrated with core functions]
    KI --> SV183[SV 18.3<br/>Separate AI domain in the 6G Core]
    SV181 --> COEX[Proposed coexistence architecture]
    SV183 --> COEX
    COEX --> SIDE[Sidecar: proposed implementation choice]
    COEX --> COMMON[Common intent, capability access,<br/>coordination and feedback]
```

**Source snapshot and records:**

| Item | Detail reported in the presentation |
| --- | --- |
| Release | Release 20 |
| Study | TR 23.801-01, *Study on Architecture for 6G System* |
| Latest draft stated | V0.10.0, listed as uploaded 29 October 2026 |
| Meetings cited | SA2#175 (May 2026) and SA2#176 (August 2026) |
| Primary variants | SV 18.1 integrated; SV 18.3 separate AI domain |
| Important qualification | Draft study and architecture proposal; not a finalized normative design |

### Contribution timeline as reported

The source describes official 3GPP records as verifying contribution identifiers and participant-authored sources as explaining technical content:

| Timing | Record or source described in the PDF |
| --- | --- |
| May 2026, SA2#175 | S2-2604901 for SV 18.1 and S2-2605287 for a separate domain |
| July 2026 | Internet-Draft `draft-ly-multi-agent-in6g-00`, describing clauses 6.18.1.1.1 and 6.18.3.1.1 of the study |
| August 2026, SA2#176 | S2-2607841 on an evolved 5G Core and a separate AI domain; the cited meeting document list also includes SV updates and an enhanced-NEF pseudo change request (pCR) |
| September 2026 | Ericsson article *Designing a 6G core network for AI agents, intents, and new services*, described as the primary explanation of its AI-domain proposal |
| Date not stated | FLECON-6G contribution register lists S2-2602386 and S2-2605619 |
| 29 October 2026 | TR 23.801-01 V0.10.0 upload date stated by the presentation |

These are the PDF's account of records and sources. Consult the current 3GPP record before using them as current status or normative requirements.

## 2. The two integration approaches

### 2.1 AI integrated with 6G Core functions (SV 18.1)

In SV 18.1, AI-capable functions participate directly in the core architecture. The study variant includes:

- **Agent functions** for planning/coordinating and execution.
- **Supporting intermediary functions**, including bridging, intent-based access, and governance.
- **Repository functions** for agents and tools.
- Interactions with traditional and AI-capable network functions, using network capabilities to fulfil requests.

The presentation also notes a FLECON-6G proposal in which AI-enabled NFs produce local insights and support intent-driven operation. The figure describes a high-level functional relationship; it does not prescribe a concrete NF protocol or a specific set of NF names.

```mermaid
flowchart TB
    REQUEST[Request] --> AGENT[Agent functions<br/>Planner / coordinator and executors]
    AGENT <--> INTER[Supporting intermediary functions<br/>Access, bridging and governance]
    AGENT <--> REPO[Repository functions<br/>Agent and tool registration]
    INTER <--> NET[Traditional network functions]
    REPO <--> NET
    INTER <--> AINF[AI-capable network functions]
    REPO <--> AINF
    AGENT -->|planned service or tool invocation| NET
    AGENT -->|planned service or tool invocation| AINF
```

#### Local inference placement options

The integrated arrangement allows three placements:

| Placement | Meaning | Architectural qualification |
| --- | --- | --- |
| Embedded component | Inference is part of the NF itself. | Internal NF implementation choice. |
| Sidecar | Separately managed software deployed alongside the NF. It provides local inference while the NF executes its defined procedures. | Sidecar is a presentation proposal and implementation choice; it is not an entity defined by the cited study. |
| Nearby inference service | The NF calls a service located close to it. | Suitable only when the complete request/response path meets the task's requirements. |

The architecture should describe externally visible functions and interactions independently of these internal deployment choices.

### 2.2 Separate logical AI subsystem (SV 18.3)

SV 18.3 describes an operator-managed AI domain that is logically separate from the PS domain while remaining within the overall 6G Core architecture. AI-domain functions process AI-related requests; a **translator function** maps relevant requests to services exposed by connectivity NFs. The source reports that a separate AI domain is compatible with AI used internally in PS-domain functions.

```mermaid
flowchart LR
    subgraph CORE[Overall 6G Core]
      subgraph AID[Operator-managed AI domain]
        AIF[AI-domain functions<br/>Requests, coordination and capability use]
        TF[Translator function<br/>Maps selected actions to NF services]
        SUPPORT[Supporting functions<br/>Security, policy enforcement and context management]
        AIF --> TF
        SUPPORT -. governs .-> AIF
        SUPPORT -. governs .-> TF
      end
      subgraph PSD[PS domain / connectivity network functions]
        CNF1[Connectivity NF]
        CNF2[Connectivity NF]
        ENEF[Enhanced NEF<br/>Intent-based closed loop]
        INTERNAL[AI used internally where implemented]
        CNF1 --- INTERNAL
        CNF2 --- INTERNAL
      end
      TF <-->|NF service requests;<br/>capability and monitoring exchange| CNF1
      TF <-->|NF service requests;<br/>capability and monitoring exchange| CNF2
      ENEF -. closed-loop interworking .-> AIF
    end
    PSD -.-|Logical separation| AID
```

**Logical separation is not physical separation.** The separate subsystem may be co-located with core functions, placed at an edge site, or distributed across infrastructure. Physical placement should follow response time and processing scope. Defined interfaces connect the logically distinct components in each placement.

### 2.3 Deployment flexibility

```mermaid
flowchart TB
    subgraph LOGICAL[Logical architecture]
      CONN[Connectivity functions] <-->|Defined interfaces| AI[Separate AI subsystem]
    end
    subgraph PHYSICAL[Possible physical placement]
      CORE[Core site: core functions and AI co-located]
      EDGE[Edge site: core functions and AI at edge]
      DIST[Distributed infrastructure: AI functions across sites]
    end
    LOGICAL -. may be deployed as .-> CORE
    LOGICAL -. may be deployed as .-> EDGE
    LOGICAL -. may be deployed as .-> DIST
```

## 3. Capabilities common to both variants

The proposal keeps a common set of capabilities while allowing the hosting functions to differ between SV 18.1 and SV 18.3. Governance and policy enforcement apply across both.

### 3.1 Capability set and solution-variant references

| # | Common capability | Study reference given in the PDF |
| --- | --- | --- |
| 1 | Entry point and intent transport | SV 18.4, 18.5 |
| 2 | Intent handling | SV 18.2 |
| 3 | Intent fulfilment | SV 18.6 |
| 4 | Requests without intent | SV 18.10, 18.11 |
| 5 | AI capability access | SV 18.16 to 18.18 |
| 6 | Capability exchange and monitoring | SV 18.19 |
| 7 | Intent-based closed loop | pCR on an enhanced NEF |
| G | Governance and policy enforcement | Cross-cutting in SV 18.1 and 18.3 |

The source's capability categories are: access and intent (1–4), AI capability access (5), monitoring and closed loop (6–7), and cross-cutting governance (G).

### 3.2 Host-function mapping

| Capability | SV 18.1: integrated agents | SV 18.3: separate AI domain |
| --- | --- | --- |
| **1. Entry point and intent transport** | Intent-based access intermediary receives intents from the UE and AF. | AI-domain entry point receives intents from the UE and AF. |
| **2. Intent handling** | Planner or coordinator agent interprets the intent. | AI-domain functions behind the entry point interpret the intent. |
| **3. Intent fulfilment** | Executor agents invoke NF services and procedures. | Translator maps selected actions to PS-domain NF services. |
| **4. Requests without intent** | Agent functions also serve requests that do not arrive as an intent. | AI-domain functions behind the entry point also serve requests without intent. |
| **5. AI capability access** | Repository functions register agents and tools; executor agents invoke registered tools. | AI-domain functions discover capabilities and use the translator to reach NF services. |
| **6. Capability exchange and monitoring** | Agent functions exchange capabilities and request monitoring from NFs. | AI-domain functions request monitoring from PS-domain NFs through the translator. |
| **7. Intent-based closed loop** | Enhanced NEF exposes the closed loop and interworks with agent functions. | Enhanced NEF in the PS domain exposes the closed loop and interworks with AI-domain functions. |
| **G. Governance and policy enforcement** | Governance intermediary. | Supporting functions, including security and policy enforcement. |

### 3.3 Intent lifecycle across variants

The logical steps stay the same even though the host function changes:

```mermaid
sequenceDiagram
    participant C as UE or AF
    participant E as Entry / access intermediary
    participant H as Planner or AI-domain functions
    participant X as Executor or translator
    participant N as Connectivity NF
    participant M as Enhanced NEF / monitoring

    C->>E: 1. Submit intent / transport to core
    E->>H: 2. Deliver intent for interpretation
    H->>X: 3. Select fulfilment action
    X->>N: Invoke NF service or procedure
    N-->>X: Result / service response
    N-->>M: Capability or monitoring information
    M-->>H: 6. Capability exchange / monitoring feedback
    M-->>C: 7. Intent-based closed-loop exposure
```

For **SV 18.1**, E is the intent-based access intermediary, H is the planner/coordinator agent, and X is executor agents. For **SV 18.3**, E is the AI-domain entry point, H is AI-domain functions, and X is the translator. In both, the enhanced NEF is the closed-loop exposure point. The numbered capabilities 4 (requests without intent) and 5 (capability access) are additional paths, not mandatory stages in every intent request.

### 3.4 Placement diagrams by variant

```mermaid
flowchart LR
    subgraph V181[SV 18.1 — agent functions integrated in the 6G Core]
      UE1[UE] --> ACCESS[Intent-based access]
      AF1[AF] --> ACCESS
      ACCESS --> PLAN[Planner / coordinator]
      PLAN --> EXEC[Executors]
      EXEC <--> REPO[Repositories: agents and tools]
      EXEC --> NF[Traditional and AI-capable NFs]
      PLAN -. capability exchange / monitoring .-> NF
      GOV[Governance intermediary] -. applies policy .-> PLAN
      NF --> NEF1[Enhanced NEF]
      NEF1 -. intent-based closed loop .-> ACCESS
    end
```

```mermaid
flowchart LR
    subgraph CORE[6G Core]
      subgraph V183[SV 18.3 — operator-managed AI domain]
        UE2[UE] --> ENTRY[AI-domain entry point]
        AF2[AF] --> ENTRY
        ENTRY --> DOMAIN[AI-domain functions]
        DOMAIN --> TRANS[Translator]
        SUPPORT[Security, policy enforcement,<br/>context management] -. governs .-> DOMAIN
        SUPPORT -. governs .-> TRANS
      end
      subgraph PS[Logically separate PS domain]
        TRANS --> CNF[Connectivity NFs]
        CNF <--> NEF2[Enhanced NEF]
      end
      NEF2 -. intent-based closed loop .-> DOMAIN
    end
```

## 4. Recommended allocation of AI work

### 4.1 Four task properties determine placement

Choose the arrangement for the task—not by assuming that one location fits every capability. The PDF compares these properties:

| Task property | Favors AI closely associated with an NF | Favors separate AI subsystem |
| --- | --- | --- |
| Response deadline | Short, explicitly defined procedural deadline. | Longer processing or observation intervals. |
| Decision scope | Relevant NF and its current operational context. | Multiple NFs, services, or wider network objectives. |
| Location of required context | Current state held by the NF. | Information combined from multiple NFs. |
| Computational requirements | Local resources sufficient for inference. | More processing time for analysis and training. |

### 4.2 Local inference path

For a short-deadline decision based on current NF state, execute inference close to that NF. The NF—not the model—retains authoritative state and performs the network action.

```mermaid
sequenceDiagram
    participant N as Network / connectivity NF
    participant L as Local AI component
    participant A as Separate AI subsystem
    N->>L: 1. Current NF context
    A-->>L: Versioned model and operating parameters
    activate L
    L->>L: 2. Run inference
    L-->>N: 3. Prediction, recommendation, or bounded result
    deactivate L
    N->>N: 4. Validate result against procedures and operator policy
    N->>N: 5. Execute authorized network action
```

A sidecar is appropriate only where local context access and execution resources allow the **complete** decision path to meet the required deadline. The source does not assign a universal numeric latency threshold.

### 4.3 Engineer the complete deadline

The procedural timing budget includes every stage, not just model execution:

```mermaid
flowchart LR
    C[Context acquisition] --> X[Communication] --> Q[Queuing] --> I[Inference] --> V[Validation] --> E[Execution] --> D[Procedural deadline]
    I -. immediate inference beside NF .-> LOCAL[Local execution]
    TRAIN[Model training, evaluation<br/>and broader coordination] -. performed separately .-> SHARED[Separate subsystem]
```

Co-location can reduce communication distance, but the end-to-end path still needs engineering and measurement. Account for context acquisition, communication, queuing, inference, validation, and execution. Keep model training, evaluation, and wider coordination separate from the immediate inference step where the deadline requires it.

### 4.4 Separate-subsystem responsibilities and outputs

The separate subsystem is proposed to provide shared capabilities for longer observation periods, information combined from multiple NFs, and tasks requiring more processing time.

| Inputs / drivers | Proposed subsystem responsibilities | Outputs to local NFs and local AI components |
| --- | --- | --- |
| Longer observation periods | Broader network analysis | Models |
| Information from multiple NFs | Model training and evaluation | Recommendations |
| More processing time | Policy preparation | Policies |
| Cross-function requirements | Coordination of objectives across functions | Operating parameters, where appropriate |
| Deployment operations | Management and orchestration | Outputs used within applicable scope and validity period |

The subsystem may also serve a short-deadline task if its actual deployment and processing path meet that task's deadline; this is a measured engineering decision, not a categorical prohibition.

### 4.5 Division of responsibilities

| Aspect | AI closely associated with an NF | Separate AI subsystem |
| --- | --- | --- |
| Primary role | Inference for an immediate local decision. | Broader analysis, coordination, and shared AI services. |
| Decision scope | Relevant NF and its current operational context. | Multiple NFs, services, or wider network objectives. |
| Preferred timing | Short, explicitly defined procedural deadline. | Longer processing or observation intervals, with faster services where required. |
| Model lifecycle | Execute selected model and report observed results. | Train, evaluate, select, and distribute models with management functions. |
| Typical outputs | Timely inference result for responsible NF. | Models, policies, recommendations, and coordinated objectives. |

This split is an engineering proposal in the presentation and is explicitly separate from any standardized 3GPP latency classification.

## 5. Cooperation between the two arrangements

One capability can use both arrangements during its lifecycle: shared training and evaluation, local operational inference, network-function execution, and outcome feedback.

```mermaid
flowchart LR
    SAI[Separate AI subsystem] -->|1. Evaluated, versioned model;<br/>objectives, scope and validity| LOCAL[NF and local AI]
    LOCAL -->|2. Inference on current NF context| LOCAL
    LOCAL -->|3. Validated result| NF[Responsible NF]
    NF -->|Authorized execution under NF procedures| NET[Network action]
    LOCAL -->|4. Measured local outcomes| SAI
    NF -->|4. Measured network outcomes| SAI
    SAI -->|Evaluation and shared-model/objective updates| SAI
```

The four operational steps are:

1. **Prepare and distribute:** subsystem distributes evaluated models and agreed objectives with versions, operating scope, and validity conditions.
2. **Infer using current context:** local component applies the selected model to NF context and returns a result within the deadline.
3. **Execute through the NF:** NF applies the result within its authorized responsibility and network procedures.
4. **Return outcomes:** local component and NF return measured outcomes for model evaluation and updates to shared models and objectives.

### 5.1 Required relationship information between loops

The interfaces between shared and local decision loops should make the following explicit:

| Interface item | Meaning |
| --- | --- |
| Decision authority | Which party may make each decision. |
| Permitted changes | Which items that decision may change. |
| Validity period | How long that decision remains valid. |
| Precedence | The ordering between shared and local decisions. |
| Versions | Consistent model and policy versions. |

Shared objectives and local decisions need defined precedence. Decisions must preserve the responsible NF's execution authority and procedures. The interface makes coexistence an explicit relationship rather than an implicit assumption.

## 6. Recommended architecture and standardization direction

### 6.1 Five principles

The presentation recommends that standardization support both integration methods within one common functional architecture:

1. **Support coexistence.** Permit AI in or closely associated with an NF alongside a separate logical subsystem. Operators can select an arrangement per capability.
2. **Keep deployment flexible.** Define externally visible functions, services, and interactions. Embedded components, sidecars, and shared inference services remain implementation choices when they meet required behavior.
3. **Define interoperable exchanges.** Specify exchange of context, inference requests and results, model information, and policy constraints; include timing and validity where needed.
4. **Coordinate decision authority.** Define scope, precedence, and execution responsibility for local decisions and decisions coordinated across functions.
5. **Preserve operator choice.** Let operators choose enabled capabilities and their use. Each NF and deployment may implement one arrangement or both.

### 6.2 What to specify versus leave to implementations

| Proposed 3GPP-visible behavior | Implementation and operator choice |
| --- | --- |
| Externally visible functions, services, and interactions. | Inference arrangement: embedded, sidecar, or shared inference service. |
| Exchanges: context, inference requests/results, model information, policy constraints, timing, and validity. | AI capabilities enabled and how they are used. |
| Decision relationships: scope, precedence, and execution responsibility. | Extent of support: one arrangement or both in each NF and deployment. |

Implementations may differ internally as long as they satisfy the specified external behavior and operator policy.

## 7. Proposed blueprint and detailed interpretation

### 7.1 End-to-end functional blueprint

```mermaid
flowchart TB
    UE[UE] -->|Intent or request| ENTRY
    AF[Application function] -->|Intent or request| ENTRY

    subgraph CORE[6G Core — common functional architecture]
      subgraph COMMON[Common capabilities; host depends on SV 18.1 or SV 18.3]
        ENTRY[1. Entry point and intent transport] --> INTENT[2. Intent handling]
        INTENT --> FULFIL[3. Intent fulfilment]
        REQUESTS[4. Requests without intent] --> INTENT
        CAP[5. AI capability access] <--> INTENT
        MON[6. Capability exchange and monitoring]
        LOOP[7. Intent-based closed loop]
        GOV[Governance, security and policy enforcement]
        GOV -. constrains .-> INTENT
        GOV -. constrains .-> FULFIL
        GOV -. constrains .-> CAP
      end
      subgraph SHARED[Separate logical AI subsystem]
        ANALYSIS[Network analysis]
        TRAIN[Model training and evaluation]
        POLICY[Policy preparation]
        OBJECTIVES[Objective coordination]
        TRANSLATOR[Translator function in SV 18.3]
        ANALYSIS --> TRAIN --> POLICY --> OBJECTIVES
      end
      subgraph NETWORK[PS domain / connectivity NFs]
        NFA[Connectivity NF A]
        NFB[Connectivity NF B]
        NEF[Enhanced NEF]
      end
      subgraph NEAR[NF-associated inference; optional per NF]
        LOCAL1[NF A local AI]
        LOCAL2[NF B local AI]
      end
      FULFIL -->|SV 18.1 executors or SV 18.3 translator| TRANSLATOR
      TRANSLATOR --> NFA
      TRANSLATOR --> NFB
      FULFIL --> NFA
      FULFIL --> NFB
      NFA <--> LOCAL1
      NFB <--> LOCAL2
      NFA --> NEF
      NFB --> NEF
      MON <--> NFA
      MON <--> NFB
      NEF -. intent-based feedback .-> LOOP
      LOOP -. interworks with .-> INTENT
      NFA -. measured outcomes / context .-> ANALYSIS
      NFB -. measured outcomes / context .-> ANALYSIS
      TRAIN -. selected, versioned models .-> LOCAL1
      TRAIN -. selected, versioned models .-> LOCAL2
      POLICY -. scoped policies and operating parameters .-> LOCAL1
      POLICY -. scoped policies and operating parameters .-> LOCAL2
    end
```

The diagram brings the source's six summary points together: AI can run within or beside NFs and in a separate logical subsystem; local inference is for real-time decisions when the whole path meets its deadline; the subsystem supports non-real-time work and broader coordination; context, models, policy, and feedback connect the arrangements through defined interfaces; task properties and operator policy select placement; intent, capability access, and closed-loop operation apply to both variants.

### 7.2 Architecture and operational constraints

- **Preserve NF authority:** inference supplies a prediction, recommendation, or bounded result. The responsible NF validates it and executes the network action under its procedures and operator policy.
- **Use task-based placement:** decide using deadline, scope, context location, and compute requirement. Avoid an unsupported universal latency cutoff.
- **Make shared inputs explicit:** include context and model/policy versioning, scope, validity, and operating parameters in the appropriate exchanges.
- **Constrain cross-function decisions:** identify who has authority, which parameters may change, and how shared and local decisions take precedence.
- **Keep logical architecture distinct from deployment:** the AI subsystem can be co-located, at an edge site, or distributed; embedded inference, sidecars, and nearby services are implementation choices.
- **Retain governance in both variants:** SV 18.1 associates governance with an intermediary; SV 18.3 identifies supporting functions for security, policy enforcement, and context management.
- **Keep standards status accurate:** this is a proposed architecture derived from a draft study and contributions. It does not claim that the proposed sidecar, named diagram interactions, or complete blueprint are already standardized.

### 7.3 Security and safety integration notes for this repository

The source calls out governance, security, and policy enforcement as cross-cutting capabilities but does not define a detailed security protocol. The following are design implications for integrating the proposal with this repository's security focus, not claims attributed to the PDF or mandated 3GPP behavior:

- Authenticate and authorize identities for NFs, agents, tools, translators, and AI-domain services before capability discovery or invocation; apply least privilege and operator policy.
- Treat NF context, model artifacts, recommendations, policies, and outcomes as integrity- and confidentiality-sensitive data. Protect interfaces and verify artifact provenance and version before activation.
- Scope every model/policy distribution by target NF or capability, allowed changes, validity period, and rollback/revocation state.
- Keep the NF as the final enforcement point for bounded AI recommendations. A model or agent must not bypass NF procedures, authorization, or safety interlocks.
- Monitor capability registration, invocations, model/policy changes, inference outcomes, and closed-loop actions with attributable audit records. Use measured outcomes to evaluate drift and failures.
- Fail safely on stale/invalid context, expired policy, unavailable model, or unmet deadline: follow the NF's established safe procedure rather than treating an AI result as authoritative.

These safeguards should be refined against the actual 6G security specifications and operator threat model as those mature; the PDF itself does not prescribe these implementation controls.

## 8. Source references

The following bibliography preserves the ten reference entries and descriptions from the presentation, in summarized form:

1. Jio Platforms, CATT, China Mobile, Huawei, HiSilicon, and Google, contribution on architecture principles for requests without intent, 3GPP SA2#175, Dalian, May 2026, agenda item 20.6.18 (KI 18); the presentation says it is recorded in a whatthespec.net meeting summary.
2. Jio Platforms, Ericsson, AT&T, T-Mobile, Qualcomm, vivo, and NTT, contribution on handling requests without intent, 3GPP SA2#175, Dalian, May 2026, agenda item 20.6.18 (KI 18); cited through the same meeting summary.
3. 3GPP, **TR 23.801-01, Study on Architecture for 6G System; Stage 2**, Release 20 draft; V0.10.0 is listed with upload date 29 October 2026 in the source PDF.
4. 3GPP SA2#175, May 2026, KI 18 draft directory; records S2-2604901 (SV 18.1), S2-2605287 (separate domain), and drafts naming SVs 18.2–18.7 and 18.9–18.20.
5. 3GPP SA2#176, August 2026, meeting document list including S2-2607841, *Evolved 5G Core and a separate AI Domain as the core network for 6G*.
6. Liang Shuang (ZTE) and Yu Menghan (China Telecom), *Multiple Agents Collaboration in 6G Network*, Internet-Draft `draft-ly-multi-agent-in6g-00`, 6 July 2026, sections 3.1 and 3.2; participant-authored, work in progress, and described as referring to clauses 6.18.1.1.1 and 6.18.3.1.1.
7. Lasse Olsson, Ralf Keller, and Goran Hall, *Designing a 6G core network for AI agents, intents, and new services*, Ericsson, 23 September 2026; described as the primary explanation of Ericsson's AI-domain proposal.
8. FLECON-6G standardisation contribution register, including S2-2602386 on distributed AI associated with NFs and S2-2605619 on the separate AI domain; participant-published register, with no meeting date stated in the presentation.
9. 3GPP SA2#176, August 2026, KI 18 draft directory; updates to SV 18.1, 18.3–18.5, 18.7–18.8, 18.10, 18.15–18.19, and 18.22, plus a pCR on an enhanced NEF for intent-based closed loops.
10. Liang Shuang (ZTE) and Yu Menghan (China Telecom), *6G progress on multi-agent collaboration*, IETF 126 DMSC session slides, July 2026; describes the two architecture variants under discussion.

## 9. Acronyms

| Acronym | Meaning |
| --- | --- |
| 3GPP | 3rd Generation Partnership Project |
| 5G | Fifth generation mobile system |
| 6G | Sixth generation mobile system |
| AF | Application function |
| AI | Artificial intelligence |
| AI/ML | Artificial intelligence and machine learning |
| DMSC | Dynamic Multi-agent Secured Collaboration |
| IETF | Internet Engineering Task Force |
| KI | Key issue |
| NEF | Network exposure function |
| NF | Network function |
| pCR | Pseudo change request |
| PS | Packet-switched |
| SA2 | 3GPP Service and System Aspects Working Group 2 |
| SV | Solution variant |
| TR | Technical Report |
| UE | User equipment |

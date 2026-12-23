<h1 align="center">Conclusion</h1>

This document proposes a Network Security Hub that assesses devices and AI agents before they access a 5G Core network. This part summarizes what the design establishes, what the prototype shows, where the limits are, and what should happen next.

## Summary of the proposal

The Hub adds a separate security layer around the 5G Core. It combines cryptographic device identity, device posture, and risk signals into scoped input for the network functions that make access decisions.

Three principles run through every part of the design:

- **Supplement, do not replace.** The Hub adds to 3GPP subscriber authentication, network-function security, and service authorization. It never takes their place.
- **Stay out of the user-data path.** User traffic continues through the RAN, UPF, and data network. Enforcement stays with the network function or gateway that owns the action.
- **Keep AI advisory.** AI agents provide evidence and recommendations. The responsible network function or operator validates them and keeps the authority to act.

## Main conclusions

| Topic | Conclusion |
| --- | --- |
| Access security | Device identity and posture strengthen an access decision only when they are verified, current, and combined with subscriber authentication. |
| Mission-critical service | Availability is part of security. A Hub outage must not interrupt ongoing critical calls or open unrestricted access. |
| 5G vulnerabilities | Signaling floods and container or orchestration compromise need the most urgent assessment. User-plane visibility and slice isolation also need more attention. |
| AI agents | Each agent needs its own verifiable identity, narrow and short-lived permissions, and a revocation path that works across protocols. |
| 6G evolution | Protection should extend to lower-layer signaling and broadcast information, with separate keys for each role and room to change algorithms. |
| Cryptographic change | Cryptographic agility should be designed in from the start so that the move to post-quantum algorithms does not require a redesign. |

## What the prototype shows

The packet-model simulation illustrates why encryption alone is not enough. In the included example scenario, two aligned bits are flipped in each of 100 encrypted packets:

- **With ciphering only,** 49 of the 100 altered packets are accepted by the receiver as valid data.
- **With integrity protection enabled,** all 100 altered packets are rejected.

These figures come from a synthetic model, not from a radio or a live network. They support one practical recommendation: enable and verify user-plane integrity protection wherever the deployment supports it.

The device clearance demonstration shows the access flow on synthetic data. A trained agent obtains clearance with a signed token, the gateway rejects a tampered token, and the agent refuses to sign for anomalous telemetry.

## Limits of this work

- The design has not been deployed or tested in an operator network, and the Hub integrations are proposals rather than standardized 3GPP interfaces.
- The prototype uses synthetic data. Its models are not calibrated for real traffic and must not drive production decisions.
- The simulation covers packets only. It does not model radio waveforms, a real NR protocol stack, or an attacker's ability to intercept a transmission.
- The 6G material follows studies and proposals that are still changing.
- Alignment with a standard in this document is a design aim, not a claim of compliance.

## Recommended next steps

1. **Confirm the foundation.** Inventory devices, network functions, interfaces, and existing controls, then threat-model each trust boundary.
2. **Close known gaps first.** Verify integrity protection, signaling rate limits, N4/PFCP peer authentication, and container security in the current network.
3. **Pilot one bounded use case.** Connect the Hub to a single supported enforcement point in a lab, with deny-by-default policy and full audit logging.
4. **Test failure as well as success.** Exercise Hub outage, revocation, overload, and recovery before any mission-critical use.
5. **Validate with representative data.** Replace the synthetic baselines with authorized data, and measure false positives and missed detections.
6. **Plan the cryptographic transition.** Record where each algorithm is used and prepare a tested migration path to post-quantum cryptography.

## Closing remarks

Securing mission-critical 5G, and later 6G, depends on layers of protection that keep working when one of them fails. The Security Hub contributes to those layers by making device and agent trust visible, verifiable, and open to audit, while the network keeps control of its own decisions. Its value will depend on careful integration, honest testing, and continued human oversight.

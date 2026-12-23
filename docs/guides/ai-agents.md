<h1 align="center">Security Hub AI agents and ML baseline</h1>

This package is a runnable, defensive reference implementation of the AI-infusion design in [`docs/design/6g-core-ai-infusion.md`](../design/6g-core-ai-infusion.md). It maps intent handling, placement, local inference, cross-NF analysis, governance, and translation to explicit Python components. It is a prototype, not a 3GPP implementation or production-ready control plane.

## Safety and integration boundary

- Agents produce anomaly assessments, placement decisions, and plans for operator review. `AgentPlan.executable` is always false; no module connects to a live 5G Core or applies a network change.
- The translator accepts only registered read-only telemetry query shapes. Integrations must enforce authorization again at the resource-owning gateway/NF.
- Governance consumes an already verified identity assertion. It does not implement credential signature, revocation, key custody, or workload attestation; supply those through a trusted identity adapter.
- Do not use this package to process subscriber secrets, authentication vectors, private keys, raw prompts, or unrestricted subscriber identifiers.
- The included telemetry is synthetic. Train against authorized, representative, labeled-as-benign baseline windows, validate false-positive/negative behavior, and use operator-approved thresholds before operational evaluation.

## Layout

```text
src/security_hub/
  agents/       governance, intent planning, placement, local inference, analysis, translation
  gateway/      core ingress gateway simulation (legacy extra)
  ml/           fixed telemetry features, robust baseline detector, JSONL training CLI
tests/          unit and safety-boundary tests
examples/       synthetic inputs and the device clearance demo
```

## Train and use a baseline

Requires Python 3.10 or later. The baseline and OTA tools require no runtime third-party packages. The experimental `device_agent` and `core_gateway` modules require the optional `legacy` extra (`python -m pip install '.[legacy]'`).

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -e .
python -m security_hub.ml.train examples/normal_telemetry.jsonl /tmp/security-hub-model.json
```

Training JSONL contains one object per event, with all six finite, non-negative metrics:

```json
{"event_id":"event-1","metrics":{"request_rate_per_s":110,"error_rate":0.008,"latency_ms":34,"auth_failures_per_min":0,"resource_utilization":0.42,"unique_peers_per_min":8}}
```

The detector uses per-feature medians and median absolute deviations (with an IQR/constant-feature fallback). Its score is the largest robust z-score; the default alert threshold is 3.5. This is a transparent baseline, not a calibrated threat classifier. Evaluate it against representative benign and labeled anomalous data before relying on alerts. Model files are JSON rather than executable pickle artifacts.

Run tests with `python -m unittest discover -s tests`. Tests that need the `legacy` extra are skipped when it is not installed.

## Device clearance demo

With the `legacy` extra installed, run `python examples/run_simulation.py`. It shows a trained edge agent obtaining clearance with a signed token, the gateway rejecting a tampered token, and the agent refusing to sign for anomalous telemetry. An agent with fewer than 20 benign training samples never requests clearance.

## Component map

This map covers the current components and will be expanded as agents are added.

| Agent Component | Purpose |
| --- | --- |
| `IntentCoordinatorAgent` | Authorize intent and create a non-executable plan. |
| `PlacementPolicy` | Select NF-local versus separate-subsystem processing from deadline, scope, context, and compute properties. |
| `LocalInferenceAgent` | Score one NF telemetry event using the trained baseline. |
| `NetworkAnalysisAgent` | Correlate local assessments across distinct NFs as advisory signals. |
| `GovernanceAgent` | Enforce a deterministic allowlist over verified identity, issuer, capability, and target inputs. |
| `CapabilityTranslatorAgent` | Map approved read-only monitoring capabilities to fixed request schemas. |
| `RobustBaselineDetector` | Train, persist, load, and score the ML baseline without unsafe pickle loading. |

Use the model lifecycle and NF authority rules in the design note: an inference result is only an input for the responsible NF/operator, which retains decision and execution authority.

## OTA packet-model simulation

The OTA implementation is an isolated, socket-free `packet_model` that follows
[`docs/design/ota-bit-flip-simulation-design.md`](../design/ota-bit-flip-simulation-design.md).
It validates the 40-byte packet fixture, protects an arithmetic PDU, applies a
predefined post-protection mask, records a single final disposition, and exports
only sanitized aggregate evidence. `nr_loopback`, OAI, and RF/waveform claims
are explicitly unsupported.

Run the synthetic scenario and write only lab artifacts under `artifacts/`:

```sh
python -m security_hub.ml.ota_train models/ota-simulation-anomaly-v1.json
security-hub-run-ota examples/ota_packet_scenario.json --demo-context --no-pacing
```

The committed model is trained from 320 deterministic nominal rows and has a
240-row held-out validation gate. `OtaSimulationAnalysisAgent` requires a
passed artifact, rejects no-injection reports, always requires human review,
and sets `executable` to false. The command-line tool still completes runs without
injected packets and reports them as not assessed. Expect every attacked
`packet_model` run to be flagged, because all of its packets carry a mutation. Model output is not evidence for production
admission, quarantine, or protection-policy changes.

<h1 align="center">Customer delivery guide</h1>

This is a research design and isolated software prototype, **not a production
5G security product**, a 3GPP implementation, or evidence of compliance.
Assessments are advisory and require human review. The packet simulation is
not an RF, waveform, or live-network test. Do not use real subscriber data,
credentials, private keys, or sensitive network telemetry with the examples.
See `docs/guides/ai-agents.md` for the integration and safety boundaries.

## Contents

- `packages/`: Python wheel and source distribution.
- `examples/` and `models/`: synthetic input and the validated simulation model.
- `docs/`, `docs/guides/ai-agents.md`, and `README.md`: design and usage documentation.
- `LICENSE`: project license; `SHA256SUMS`: checksums of the other files.

Third-party reference PDFs are not included. Links to `references/` in the
documentation therefore do not resolve within the ZIP; consult the
[repository](https://github.com/rajibdash/Security-Hub-framework-design-for-5G-CN)
and obtain reference publications from their respective owners. Check rights
before redistributing any third-party materials.

## Install and run

Extract the ZIP and open a terminal in its root. Python 3.10 or later is
required. The commands below use a POSIX shell; on Windows activate with
`.venv\Scripts\activate` instead.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install packages/*.whl
security-hub-train-baseline examples/normal_telemetry.jsonl baseline-model.json
security-hub-run-ota examples/ota_packet_scenario.json --demo-context --no-pacing
```

The simulation writes local artifacts under `artifacts/ota`. The included
model and fixed demo keys are for the synthetic packet model only. The wheel
has no mandatory third-party runtime dependencies. The separate experimental
device agent and gateway modules require the optional `legacy` extra and
network access to install its dependencies; they are not production security
controls.

On systems with `sha256sum`, verify the package files from the extracted root
with `sha256sum -c SHA256SUMS`. Checksums detect corruption but do not
authenticate the publisher.

## Rebuild

From a repository checkout, install the `build` package and run:

```sh
python -m pip install build
python scripts/build_delivery.py
```

The result is `dist/security-hub-delivery.zip`. CI builds and tests the ZIP
and publishes it as a workflow artifact; it is not automatically released or
sent to a customer.

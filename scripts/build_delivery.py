"""
Author: Rajib Dash
Description: Build the customer delivery ZIP from the repository checkout.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist" / "security-hub-delivery.zip"


def main() -> None:
    with tempfile.TemporaryDirectory() as temporary:
        packages = Path(temporary) / "packages"
        subprocess.run(
            [sys.executable, "-m", "build", "--outdir", str(packages), str(ROOT)],
            check=True,
        )
        files = {
            f"packages/{path.name}": path
            for path in packages.iterdir()
            if path.is_file()
        }
        for name in (
            "README.md",
            "DELIVERY.md",
            "LICENSE",
            "docs/guides/ai-agents.md",
            "docs/README.md",
            "docs/conclusion.md",
            "docs/design/6g-access-stratum-security.md",
            "docs/design/6g-core-ai-infusion.md",
            "docs/design/agentic-ai-identity-framework.md",
            "docs/design/design-notes.md",
            "docs/design/ota-bit-flip-simulation-design.md",
            "docs/reference-synthesis.md",
            "docs/security-hub-framework-design-for-5g-core-networks.pdf",
            "examples/normal_telemetry.jsonl",
            "examples/ota_packet_scenario.json",
            "examples/run_simulation.py",
            "models/ota-simulation-anomaly-v1.json",
        ):
            files[name] = ROOT / name

        checksums = "".join(
            f"{hashlib.sha256(path.read_bytes()).hexdigest()}  {name}\n"
            for name, path in sorted(files.items())
        )
        OUTPUT.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(OUTPUT, "w", compression=ZIP_DEFLATED) as archive:
            for name, path in sorted(files.items()):
                archive.write(path, name)
            archive.writestr("SHA256SUMS", checksums)
    print(f"Created {OUTPUT}")


if __name__ == "__main__":
    main()

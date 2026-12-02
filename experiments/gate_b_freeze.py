"""Create a deterministic, non-evidentiary Gate B enablement closure."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "csc/contracts.py",
    "csc/safety.py",
    "csc/service.py",
    "csc/gate_b.py",
    "csc/world.py",
    "Dockerfile",
    "deployments/gate_b.yaml",
    "research/cycle6/PROTOCOL.md",
    "research/cycle6/GATE_B_REGISTRY.md",
    "research/cycle6/GATE_B_PREFLIGHT.md",
    "research/cycle6/GATE_B_READINESS.md",
    "research/cycle6/GATE_B_ENABLEMENT.md",
    "tests/test_gate_b_enablement.py",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--image-id", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source_commit = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    files = {name: sha256(ROOT / name) for name in FILES}
    payload = {
        "schema": "csc.gate_b.enablement_closure.v1",
        "scope": "enablement only; no A1-A14 evidentiary attempt executed",
        "source_commit_base": source_commit,
        "image_id": args.image_id,
        "runtime_image_id": None,
        "smoke_status": "BLOCKED_IMAGE_DELIVERY",
        "files": files,
    }
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    payload["execution_identity"] = hashlib.sha256(canonical).hexdigest()
    args.output.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

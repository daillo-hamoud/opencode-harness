#!/usr/bin/env python3
"""Minimal deterministic gate runner and schema validator for gates.json."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

REQUIRED_FIELDS = (
    "id",
    "severity",
    "failure_class",
    "cwd",
    "command",
    "expected",
    "incident_source",
)
VALID_SEVERITIES = {"notify", "report"}


def validate_registry(data: object) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict) or not isinstance(data.get("gates"), list):
        return ["registry root must be an object containing a 'gates' list"]

    seen_ids: set[str] = set()
    for idx, gate in enumerate(data["gates"]):
        prefix = f"gates[{idx}]"
        if not isinstance(gate, dict):
            errors.append(f"{prefix}: entry must be an object")
            continue
        for field in REQUIRED_FIELDS:
            value = gate.get(field)
            if not isinstance(value, str) or not value.strip():
                errors.append(f"{prefix}: missing or empty '{field}'")
        gate_id = gate.get("id")
        if isinstance(gate_id, str):
            if gate_id in seen_ids:
                errors.append(f"{prefix}: duplicate gate id '{gate_id}'")
            seen_ids.add(gate_id)
        severity = gate.get("severity")
        if isinstance(severity, str) and severity not in VALID_SEVERITIES:
            errors.append(
                f"{prefix} ({gate_id}): severity '{severity}' must be one of {sorted(VALID_SEVERITIES)}"
            )
    return errors


def run_gate(gate: dict[str, str], root: Path) -> bool:
    cwd = (root / gate["cwd"]).resolve()
    proc = subprocess.run(
        gate["command"],
        shell=True,
        cwd=cwd,
        text=True,
        capture_output=True,
    )
    status = "PASS" if proc.returncode == 0 else "FAIL"
    print(f"[{status}] {gate['id']} (severity={gate['severity']}, exit={proc.returncode})")
    if proc.returncode != 0:
        print(f"  expected: {gate['expected']}")
        if proc.stdout.strip():
            print(f"  stdout: {proc.stdout.strip()}")
        if proc.stderr.strip():
            print(f"  stderr: {proc.stderr.strip()}")
    return proc.returncode == 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate and run harness gates.")
    parser.add_argument("--registry", default="examples/gates.example.json")
    parser.add_argument("--gate", help="Run only the gate matching this id.")
    parser.add_argument(
        "--check-schema",
        action="store_true",
        help="Validate registry schema without executing gate commands.",
    )
    args = parser.parse_args()

    registry_path = Path(args.registry).resolve()
    root = Path.cwd()
    data = json.loads(registry_path.read_text(encoding="utf-8"))

    errors = validate_registry(data)
    if errors:
        for err in errors:
            print(f"SCHEMA ERROR: {err}", file=sys.stderr)
        return 2

    if args.check_schema:
        print(f"OK: {len(data['gates'])} gate(s) passed schema validation.")
        return 0

    gates = data["gates"]
    if args.gate:
        gates = [g for g in gates if g["id"] == args.gate]
        if not gates:
            print(f"ERROR: unknown gate id '{args.gate}'", file=sys.stderr)
            return 2

    all_passed = True
    for gate in gates:
        if not run_gate(gate, root):
            all_passed = False
    return 0 if all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

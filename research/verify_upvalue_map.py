#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[0]
ARTIFACT = ROOT / "artifacts/keygen_upvalue_map.json"
SCRIPT = ROOT / "scripts/extract_upvalue_map.py"
EXPECTED_NAMES = [
    "z", "c", "n", "J", "w", "y", "o", "L", "K", "q", "R", "S",
    "r", "s", "m", "P", "Z", "E", "g", "e", "G", "k", "N", "_",
    "v", "d", "D", "j", "b", "l", "B", "O",
]


class Verification:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.checks = 0

    def check(self, name: str, condition: bool) -> None:
        self.checks += 1
        if not condition:
            self.failures.append(name)

    def equal(self, name: str, actual, expected) -> None:
        self.check(name, actual == expected)


def main() -> int:
    v = Verification()
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=ROOT,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        capture_output=True,
    )
    v.equal("extractor return code", result.returncode, 0)
    v.equal("extractor stderr", result.stderr, b"")
    v.equal("byte-for-byte artifact regeneration", result.stdout, ARTIFACT.read_bytes())
    report = json.loads(ARTIFACT.read_text())
    v.equal("schema", report["schema"], 1)
    v.check("scope retains unresolved runtime values", "remain unresolved" in report["scope"])
    v.equal("upvalue count", len(report["upvalues"]), 32)
    v.equal("upvalue names", [item["name"] for item in report["upvalues"]], EXPECTED_NAMES)
    v.equal("upvalue slots", [item["slot"] for item in report["upvalues"]], list(range(32)))
    by_name = {item["name"]: item for item in report["upvalues"]}
    v.equal("n initial value", by_name["n"]["initial_number"], 16)
    v.equal("J initial value", by_name["J"]["initial_number"], 1)
    v.equal("w initial value", by_name["w"]["initial_number"], 114)
    v.equal("o array size", by_name["o"]["array_size"], 257)
    v.equal("L array size", by_name["L"]["array_size"], 257)
    v.equal("K array size", by_name["K"]["array_size"], 257)
    v.equal("q array size", by_name["q"]["array_size"], 257)
    v.equal("z array size", by_name["z"]["array_size"], 32)
    v.equal("R11 local name", report["local_registers"]["11"], "X")
    v.equal("R13 local name", report["local_registers"]["13"], "Pg")
    caller = report["caller_symbolic_mapping"]
    v.equal("caller U7", caller["U7"], "L")
    v.equal("caller U8", caller["U8"], "K")
    v.equal("caller U31", caller["U31"], "O")
    v.equal("caller function", caller["function"], "X[L[1496]]")
    v.equal("caller arg1", caller["arg1"], "X[K[1496]]")
    v.equal("caller arg2", caller["arg2"], "O[1496]")
    v.equal("captured pair", caller["captured_values"], [3338305603, 4])
    v.equal("runtime values not claimed", caller["runtime_values_recovered"], False)
    for name in ("o", "L", "K", "q"):
        v.equal(f"{name} cross-check entries", report["array_cross_check"][name]["entries"], 257)
        v.check(f"{name} cross-check match", report["array_cross_check"][name]["matches_source_frame"])
    v.check("no runtime pointer fields", all("pointer" not in key.lower() for key in report))
    v.check("no pointer values in upvalues", all("pointer" not in key.lower() for item in report["upvalues"] for key in item))

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} upvalue-map checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

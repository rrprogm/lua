#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[0]
ARTIFACT = ROOT / "artifacts/keygen_guest_mode_audit.json"
SCRIPT = ROOT / "scripts/audit_guest_modes.py"
MODULUS = 268435456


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
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=ROOT,
        env=env,
        capture_output=True,
    )
    v.equal("audit script return code", result.returncode, 0)
    v.equal("audit script stderr", result.stderr, b"")
    v.equal("byte-for-byte artifact regeneration", result.stdout, ARTIFACT.read_bytes())
    report = json.loads(ARTIFACT.read_text())
    v.check("scope limitation", "not a complete table replay or parity claim" in report["scope"])

    handoff = report["mode114_handoff"]
    v.equal("mode-114 opcode", handoff["o"], 40)
    v.equal("mode-114 destination mode", handoff["L"], 209)
    v.equal("mode-114 destination PC", handoff["K"] + 1, 76)
    v.equal("mode-114 raw successor", handoff["raw"]["next"], ["209:76"])

    rewrite = report["self_modifying_rewrite"]
    v.equal("rewrite input", rewrite["input"], {"o": 105, "L": 164, "K": 13, "q": 96})
    v.equal("rewrite entry count", len(rewrite["entries"]), 13)
    v.check("raw CFG rewrite match", rewrite["raw_cfg_match"])
    v.check("dispatcher source confirmation", rewrite["dispatcher_confirmed"])
    v.equal("rewrite destination opcodes", [entry["q"] for entry in rewrite["entries"]], [19, 58, 69, 83, 75, 19, 58, 48, 26, 69, 83, 75, 1])
    v.equal("rewrite alternate constants", [entry["o"] for entry in rewrite["entries"]], [5, 245219, 39957039, 268435456, 0, 5, 689279, 0, 250, 33436153, 268435456, 0, 0])

    blocks = report["standalone_replays"]
    rewritten = blocks["rewritten_209_block"]
    v.equal("rewritten result count", len(rewritten["results"]), 4)
    v.check("rewritten runtime scope", not rewritten["runtime_validated"])
    for item in rewritten["results"]:
        initial = item["initial"]
        first = (245219 * initial + 39957039) % MODULUS
        second = (689279 * first + 33436153) % MODULUS
        v.equal(f"rewritten pair {initial}", item["pair"], [first, second])
        v.check(f"rewritten CFG path {initial}", item["raw_cfg_path_match"])
    v.equal("rewritten preserved-state pair", rewritten["results"][-1]["pair"], [10438121, 203949200])

    block159 = blocks["mode52_159_block"]
    v.equal("159 result count", len(block159["results"]), 4)
    for item in block159["results"]:
        initial = item["initial"]
        output = (765311 * initial + 110501699) % MODULUS
        v.equal(f"159 pair {initial}", item["pair"], [initial, output])
        v.check(f"159 CFG path {initial}", item["raw_cfg_path_match"])

    block181 = blocks["mode52_181_to_164_block"]
    v.equal("181 result count", len(block181["results"]), 4)
    for item in block181["results"]:
        r15 = item["r15"]
        initial = item["initial"]
        first = (r15 + 41107069) % MODULUS
        second = (400761 * first + 193142997) % MODULUS
        third = (765311 * second + 110501699) % MODULUS
        v.equal(f"181 pair {r15}/{initial}", item["pair"], [second, third])
        v.check(f"181 CFG path {r15}/{initial}", item["raw_cfg_path_match"])
    v.equal("181 propagated pair", block181["results"][-1]["pair"], [128508, 211710791])

    probe = report["propagation_probe"]
    v.check("propagation is exploratory", probe["status"].startswith("exploratory only"))
    v.equal("19997 exploratory pair", probe["vararg_19997_pair"], [10438121, 203949200])
    v.equal("19998 exploratory pair", probe["vararg_19998_pair"], [128508, 211710791])
    v.check("up3 remains unresolved", any("up3" in item for item in report["unresolved"]))

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} guest-mode checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

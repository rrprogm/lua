#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[0]
ARTIFACT = ROOT / "artifacts/keygen_recursive_counter_replay.json"
SCRIPT = ROOT / "scripts/replay_recursive_counter.py"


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
    v.equal("replay return code", result.returncode, 0)
    v.equal("replay stderr", result.stderr, b"")
    v.equal("byte-for-byte artifact regeneration", result.stdout, ARTIFACT.read_bytes())
    report = json.loads(ARTIFACT.read_text())
    v.equal("schema", report["schema"], 1)
    v.check("scope limitation", "not runtime validation" in report["scope"] and "parity claim" in report["scope"])
    v.equal("runtime validation flag", report["runtime_validated"], False)
    v.equal("later producers flag", report["later_word_producers_recovered"], False)
    v.equal("root vararg", report["root_vararg"], 1)
    v.equal("terminal vararg", report["terminal_vararg"], 19998)
    v.equal("recursive call count", report["recursive_call_count"], 19997)
    v.equal("entry event count", report["entry_event_count"], 19998)
    v.equal("entry values hash", report["entry_values_sha256"], "53e4a4fa87eb847f3ecdc95da4c21d50982222be682e32d6708e45b65ac8b8d7")
    v.equal("derived initial state", report["derived_initial_state"], 135223155)
    v.check("derived seed caveat", "not independent encoder-randomness recovery" in report["derived_seed_status"])
    v.equal("root output", report["root_output"], [122146949, 21864056])
    v.equal("frame chain", [item["outputs"] for item in report["frame_chain"]], [
        [112216433, 16508204],
        [180547503, 167496318],
        [122146949, 21864056],
    ])
    v.equal("frame levels", [item["level"] for item in report["frame_chain"]], [3, 2, 1])
    v.equal("frame inputs", [item["initial"] for item in report["frame_chain"]], [157896930, 16508204, 167496318])
    transitions = report["transitions"]
    v.equal("ordinary coefficients", transitions["ordinary"]["coefficients"], [35571, 35565291, 56059189, 242678882])
    v.equal("terminal 19997 coefficients", transitions["terminal_19997"]["coefficients"], [245219, 39957039, 178405277, 103535434])
    v.equal("terminal 19998 coefficients", transitions["terminal_19998"]["coefficients"], [149139685, 148190022, 22446747, 187645])
    v.equal("ordinary return", transitions["ordinary"]["return"], [209, 76])
    v.equal("terminal 19997 return", transitions["terminal_19997"]["return"], [209, 177])
    v.equal("terminal 19998 return", transitions["terminal_19998"]["return"], [52, 164])
    v.equal("terminal 19997 example", report["terminal_examples"]["19997_at_167496318"], [10438121, 203949200])
    v.equal("terminal 19998 example", report["terminal_examples"]["19998_at_167496318"], [128508, 211710791])
    first = report["first_serialized_word"]
    v.equal("first word", first["value"], 21864056)
    v.equal("first word hex", first["little_endian_hex"], "789e4d01")
    v.equal("first SETLIST sequence", first["setlist_sequence"], 1554109)
    v.equal("first SETLIST pair", first["setlist_pair"], [21864056, 4])
    v.check("model caveat", "target identity is not independently recovered" in report["model"])
    v.check("overlay remains unresolved", any("index 1496" in item for item in report["unresolved"]))

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} recursive-counter checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

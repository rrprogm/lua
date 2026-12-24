#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[0]
ARTIFACT = ROOT / "artifacts/raw29_replay.json"
SCRIPT = ROOT / "scripts/replay_raw29.py"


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
    v.check("reduced representation scope", "original K/y parameter pairs" in report["scope"] and "not recovered" in report["scope"])
    v.equal("runtime validation flag", report["runtime_validated"], False)
    v.equal("original parameter flag", report["model"]["original_parameter_pairs_recovered"], False)
    v.equal("initial state formula", report["model"]["initial_state"], "s0=(t+adjusted_initial) mod 256")
    v.equal("recurrence formula", report["model"]["recurrence"], "s=(133*s+15) mod 256 before each output byte")
    v.equal("output formula", report["model"]["output"], "output_byte=input_byte XOR t XOR s")
    v.equal("parameter mapping", report["model"]["mapping"], "t=K XOR y; adjusted_initial=(c0-t) mod 256")
    v.equal("source count", len(report["sources"]), 7)

    known = report["known_ur"]
    v.equal("ur source offset", known["source_offset"], 173441)
    v.equal("ur length", known["length"], 2087)
    v.equal("ur input hash", known["input_sha256"], "4cc6d25cce15e5ac13448735d6d3fc1e665e7b76b29b19dd1d1f783cc043179f")
    v.equal("ur expected hash", known["expected_sha256"], "c4944ef0e12170cba9b66982ea36408b32ed2600fe973d25d52e0d68ec1a9267")
    v.equal("ur solution count", known["solution_replay_count"], 2)
    v.equal("ur solutions", [(row["c0"], row["t"], row["adjusted_initial"]) for row in known["solutions"]], [(71, 135, 192), (199, 7, 192)])
    v.check("ur outputs match", all(row["matches_recovered_2087"] and row["output_sha256"] == known["expected_sha256"] for row in known["solutions"]))

    archive = report["archive_records"]
    v.equal("archive record count", archive["record_count"], 389)
    v.equal("archive ambiguous exclusions", archive["ambiguous_records_excluded"], 3)
    v.equal("archive mismatches", archive["mismatch_count"], 0)
    v.equal("archive results hash", archive["results_sha256"], "3a849dd9ee74eb26701971cd331891fb5111413640d90db19cc334c973d7c27e")

    groups = report["entry_groups"]
    expected = {
        "nonwrite": (50, 96, "04a8db304de37edcc99c6aac3720f994deafb3dbfcb374f0e966d76e330117ce"),
        "expanded": (346, 742, "e0cdff2bd2d6d67c757efb505bb11e39335661dc0cb89ad11800dbe34b14675e"),
        "contiguous": (593, 1238, "6bb1abcf93741edca5da31e1b69102b21c11273572d5c78edf73ec2f273cbeac"),
    }
    for name, (entries, replays, digest) in expected.items():
        group = groups[name]
        v.equal(f"{name} entry count", group["entry_count"], entries)
        v.equal(f"{name} replay count", group["solution_replay_count"], replays)
        v.equal(f"{name} mismatches", group["mismatch_count"], 0)
        v.equal(f"{name} results hash", group["results_sha256"], digest)
    v.equal("total solution replays", report["total_solution_replays"], 2467)
    v.equal("total mismatches", report["total_mismatches"], 0)

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} raw-29 replay checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

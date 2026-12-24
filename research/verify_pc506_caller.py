#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[0]
ARTIFACT = ROOT / "artifacts/keygen_pc506_caller.json"
SCRIPT = ROOT / "scripts/analyze_pc506_caller.py"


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
    v.equal("caller script return code", result.returncode, 0)
    v.equal("caller script stderr", result.stderr, b"")
    v.equal("byte-for-byte caller artifact regeneration", result.stdout, ARTIFACT.read_bytes())
    report = json.loads(ARTIFACT.read_text())
    v.check("scope limitation", "runtime upvalue/table contents" in report["scope"])
    v.check("upvalue naming distinction", "not raw-CFG symbolic" in report["upvalue_naming"])
    v.equal("runtime validation flag", report["runtime_validated"], False)

    frames = report["callstack"]
    v.equal("frame 0 proto", frames["frame0"]["sizecode"], 10879)
    v.equal("frame 1 proto", frames["frame1"]["sizecode"], 10879)
    v.equal("frame 0 saved PC", frames["frame0"]["savedpc"], 508)
    v.equal("frame 1 saved PC", frames["frame1"]["savedpc"], 7890)
    v.equal("frame 0 target", [frames["frame0"]["registers"]["19"], frames["frame0"]["registers"]["20"]], [3338305603, 4])
    v.equal("frame 1 index", frames["frame1"]["registers"]["13"], 1496)
    v.equal("frame 1 target", [frames["frame1"]["registers"]["19"], frames["frame1"]["registers"]["20"]], [3338305603, 4])
    v.equal("frame 2 separate proto", frames["frame2"]["sizecode"], 871)

    coordinate = report["coordinate_evidence"]
    v.check("frame 0 adjacency evidence", "PC 506 SETLIST" in coordinate["frame0"] and "PC 508 MOVE" in coordinate["frame0"])
    v.check("frame 1 adjacency evidence", "PC 7888 CALLFB" in coordinate["frame1"] and "PC 7890 JUMP" in coordinate["frame1"])
    v.check("coordinate limitation", "not used as a universal mapping" in coordinate["alternative"])

    callee = report["callee"]
    v.equal("newtable opcode", callee["newtable_pc"]["opcode"], "LOP_NEWTABLE")
    v.equal("getvarargs opcode", callee["getvarargs_pc"]["opcode"], "LOP_GETVARARGS")
    v.equal("setlist opcode", callee["setlist_pc"]["opcode"], "LOP_SETLIST")
    v.equal("setlist destination", callee["setlist_pc"]["A"], 18)
    v.equal("setlist first register", callee["setlist_pc"]["B"], 19)
    v.equal("move opcode", callee["move_pc"]["opcode"], "LOP_MOVE")

    caller = report["caller_dataflow"]
    v.equal("caller index", caller["index_value"], 1496)
    v.equal("caller step count", len(caller["steps"]), 9)
    v.equal("caller opcodes", [step["opcode"] for step in caller["steps"]], ["LOP_GETUPVAL", "LOP_GETTABLE", "LOP_GETTABLE", "LOP_GETUPVAL", "LOP_GETTABLE", "LOP_GETTABLE", "LOP_GETUPVAL", "LOP_GETTABLE", "LOP_CALLFB"])
    v.equal("caller expression", caller["expression"], {
        "function": "R11[U7[1496]]",
        "arg1": "R11[U8[1496]] = 3338305603",
        "arg2": "U31[1496] = 4",
        "call": "R18(R19, R20) at PC 7888",
    })
    v.equal("caller captured pair", caller["captured_pair"], [3338305603, 4])

    corroboration = report["setlist_corroboration"]
    v.equal("SETLIST word event", corroboration["word_event"]["value"], 3338305603)
    v.equal("SETLIST second event", corroboration["second_event"]["value"], 4)
    v.equal("SETLIST word sequence", corroboration["word_event"]["pc"], 506)
    v.equal("recovered table entries", corroboration["recovered_table_entries"], [82, 85])
    v.equal("recovered table word hex", corroboration["recovered_table_word_le"], "4380fac6")
    v.check("SETLIST pair match", corroboration["matches_callstack_pair"])
    v.check("upvalue contents unresolved", any("U7" in item and "U8" in item and "U31" in item for item in report["unresolved"]))

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} PC-506 caller checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

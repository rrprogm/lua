#!/usr/bin/env python3

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[0]
ARTIFACT = ROOT / "artifacts/keygen_pc1780_handoff.json"
SCRIPT = ROOT / "scripts/analyze_pc1780_handoff.py"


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
    v.check("scope retains runtime limitations", "runtime table identities" in report["scope"] and "parity remain unresolved" in report["scope"])
    v.equal("runtime validation flag", report["runtime_validated"], False)

    convention = report["operand_convention"]
    v.check("SETTABLE operand order", "R[B][R[C]] = R[A]" in convention["settable"])
    v.check("GETTABLEN operand order", "C + 1" in convention["gettablen"])
    v.check("independent modulo cross-check", "PC 1769" in convention["corroboration"] and "PC 1770" in convention["corroboration"])
    v.equal("mode-114 y0 source", convention["source_needles"]["mode114_y0"], "f=R[L[Pg]];f[5][f[4]]=X[q[Pg]]")
    v.equal("mode-114 y1 source", convention["source_needles"]["mode114_y1"], "X[K[Pg]]=X[L[Pg]]%q[Pg]")
    v.equal("mode-209 y22 source", convention["source_needles"]["mode209_y22"], "X[L[Pg]](X[K[Pg]],O[Pg])")

    sequence = report["annotated_sequence"]
    v.equal("handoff sequence length", len(sequence), 12)
    v.equal("handoff sequence PCs", [row["pc"] for row in sequence], list(range(1772, 1784)))
    v.equal("GETTABLEN f5 operands", [sequence[4]["A"], sequence[4]["B"], sequence[4]["C"]], [18, 9, 4])
    v.equal("GETTABLEN f4 operands", [sequence[5]["A"], sequence[5]["B"], sequence[5]["C"]], [19, 9, 3])
    v.equal("GETTABLE X value operands", [sequence[8]["A"], sequence[8]["B"], sequence[8]["C"]], [20, 11, 21])
    v.equal("SETTABLE nested write operands", [sequence[9]["A"], sequence[9]["B"], sequence[9]["C"]], [20, 18, 19])
    v.equal("Pg increment operands", [sequence[10]["A"], sequence[10]["B"], sequence[10]["C"]], [13, 13, 2])

    source = report["source_frame"]
    v.equal("source-frame PC", source["pc"], 1780)
    v.equal("source-frame Pg", source["registers"]["13"], 144)
    v.equal("source-frame mode", source["registers"]["15"], 114)
    v.equal("source-frame opcode", source["registers"]["17"], 0)
    v.equal("source-frame X3", source["x_values"]["3"], 21864056)
    v.equal("source-frame X5", source["x_values"]["5"], 122146949)
    v.equal("source-frame f4 register", source["registers"]["19"], 129)
    v.equal("source-frame q index register", source["registers"]["21"], 3)
    v.equal("live entries at Pg144", source["array_entries_at_pg"]["144"], {"o": 0, "L": 2, "K": 0, "q": 3})
    for name in ("o", "L", "K", "q"):
        v.equal(f"{name} array entries", source["array_cross_check"][name]["entries"], 257)
        v.check(f"{name} array cross-check", source["array_cross_check"][name]["matches_source_frame"])

    handoff = report["decoded_handoff"]
    v.equal("handoff mode", handoff["mode"], 114)
    v.equal("handoff Pg", handoff["pg"], 144)
    v.equal("handoff opcode", handoff["opcode"], 0)
    v.equal("handoff f expression", handoff["f"], "U10[L[144]] = U10[2]")
    v.equal("handoff destination", handoff["destination"], "f[5]")
    v.equal("handoff key", handoff["key"], "f[4] = 129")
    v.equal("handoff value", handoff["value"], "X[q[144]] = X[3] = 21864056")
    v.equal("handoff write", handoff["write"], "f[5][129] = 21864056")
    v.equal("handoff R20 after GETTABLE", handoff["register_after_pc_1780"]["R20"], 21864056)
    v.equal("handoff first result", handoff["first_result_remaining_in_X5"], 122146949)
    v.equal("handoff static Pg increment", handoff["pg_after_pc_1782"], 146)
    v.equal("handoff runtime identity limitation", handoff["runtime_table_identity_recovered"], False)

    caller = report["caller"]
    v.equal("caller mode", caller["mode"], 209)
    v.equal("caller Pg", caller["pg"], 1496)
    v.equal("caller opcode", caller["opcode"], 22)
    v.equal("caller source expression", caller["source_expression"], "X[L[1496]](X[K[1496]], O[1496])")
    v.equal("caller annotated expression", caller["annotated_expression"], "R11[U7[1496]](R11[U8[1496]], U31[1496])")
    v.equal("caller captured arguments", caller["captured_arguments"], [3338305603, 4])
    v.equal("caller step count", len(caller["steps"]), 9)
    v.equal("caller final opcode", caller["steps"][-1]["opcode"], "LOP_CALLFB")
    v.equal("callee mode", caller["callee_mode"], 114)
    v.equal("callee Pg", caller["callee_pg"], 1)
    v.equal("callee opcode", caller["callee_opcode"], 27)
    v.equal("caller runtime limitation", caller["runtime_overlay_values_recovered"], False)

    frames = report["callstack"]
    v.equal("frame0 saved PC", frames["frame0"]["savedpc"], 508)
    v.equal("frame1 saved PC", frames["frame1"]["savedpc"], 7890)
    v.equal("frame0 mode state", [frames["frame0"]["registers"]["13"], frames["frame0"]["registers"]["15"], frames["frame0"]["registers"]["17"]], [1, 114, 27])
    v.equal("frame1 mode state", [frames["frame1"]["registers"]["13"], frames["frame1"]["registers"]["15"], frames["frame1"]["registers"]["17"]], [1496, 209, 22])
    v.equal("frame2 separate proto", frames["frame2"]["sizecode"], 871)
    v.check("unresolved runtime values retained", any("L[1496]" in item for item in report["unresolved"]) and any("producer" in item for item in report["unresolved"]))
    v.check("no runtime pointer fields", all("pointer" not in key.lower() for key in report))

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} PC-1780 handoff checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

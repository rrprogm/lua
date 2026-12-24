#!/usr/bin/env python3
"""Replay the preserved mode-114 guest path without executing Lua.

The nested R cell used by the preserved path is represented by ``up[2]``.
Helper call results and unrelated helper side effects are not modeled. This
validates the local affine frame chain only; it is not a complete table replay.
"""

from __future__ import annotations

import json
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARRAYS = json.loads((RESEARCH / "artifacts/keygen_source_arrays.json").read_text())["arrays"]
MODULUS = 268435456


class Guest5:
    def __init__(self, initial, vararg=0, arrays=None):
        self.arrays = arrays or ARRAYS
        self.x = {}
        self.up = {2: initial}
        self.varargs = [vararg]
        self.mode = 114
        self.pc = 1
        self.steps = 0
        self.path = []
        self.calls = []

    def get(self, name, pc):
        return self.arrays[name][pc - 1]

    def xget(self, index):
        return self.x.get(index)

    @staticmethod
    def truth(value):
        return value is not None and value is not False

    def run(self, limit=1000):
        while self.steps < limit:
            mode, pc = self.mode, self.pc
            self.path.append((mode, pc))
            if (mode, pc) == (209, 76):
                return {
                    "pair": [self.xget(5), self.up.get(2)],
                    "return": [mode, pc],
                    "path": self.path,
                }
            if mode != 114:
                raise ValueError(f"unsupported mode {mode} at {pc}")

            y = self.get("o", pc)
            k = self.get("K", pc)
            l = self.get("L", pc)
            q = self.get("q", pc)
            next_mode, next_pc = 114, pc + 1

            if y == 27:
                for index in range(l):
                    self.x[k + index] = self.varargs[index] if index < len(self.varargs) else None
            elif y == 38:
                self.x[k] = q
            elif y == 20:
                pass
            elif y == 19:
                next_pc = k + 1
            elif y == 3:
                next_pc = self.xget(k) + 1
            elif y == 15:
                if self.xget(q) <= l:
                    next_pc = k + 1
            elif y == 17:
                next_pc = (k if self.truth(self.xget(q)) else l) + 1
            elif y == 22:
                self.x[l] = self.xget(k) == q
            elif y == 45:
                self.x[k] = self.up.get(l)
            elif y == 31:
                self.x[q] = self.xget(k) + l
            elif y == 28:
                self.calls.append((pc, self.xget(k), self.xget(q)))
            elif y == 47:
                self.x[k] = self.xget(q) <= l
            elif y == 34:
                self.x[l] = k * self.xget(q)
            elif y == 1:
                self.x[k] = self.xget(l) % q
            elif y == 0:
                self.up[l] = self.xget(q)
            elif y == 40:
                next_mode, next_pc = l, k + 1
            else:
                raise ValueError(
                    f"unsupported mode114 y={y} at {pc}; "
                    f"arrays K={k} L={l} q={q}"
                )
            self.mode, self.pc = next_mode, next_pc
            self.steps += 1
        raise ValueError("guest replay did not terminate")


def main():
    expected = [
        [112216433, 16508204],
        [180547503, 167496318],
        [122146949, 21864056],
    ]
    chain = []
    initial = 157896930
    for expected_pair in expected:
        guest = Guest5(initial)
        result = guest.run()
        if result["pair"] != expected_pair:
            raise ValueError(f"frame mismatch: {result['pair']} != {expected_pair}")
        chain.append(
            {
                "initial": initial,
                "outputs": result["pair"],
                "return": result["return"],
                "steps": len(result["path"]),
                "calls": guest.calls,
            }
        )
        initial = result["pair"][1]

    baseline = []
    for value in (0, 1):
        guest = Guest5(value)
        result = guest.run()
        baseline.append({"initial": value, "outputs": result["pair"], "steps": len(result["path"])})

    later_guest = Guest5(initial)
    later = later_guest.run()
    report = {
        "schema": 1,
        "scope": "preserved mode-114 local affine frame chain only; not a complete 265-byte replay or parity claim",
        "lua_semantics": "0 is truthy; nil and false are falsey; comparison results remain booleans",
        "nested_cell_model": "the preserved R[2] cell value is represented by up[2]; helper side effects are not modeled",
        "modulus": MODULUS,
        "baseline": baseline,
        "chain": chain,
        "next_frame_probe": {
            "initial": initial,
            "outputs": later["pair"],
            "return": later["return"],
            "steps": len(later["path"]),
        },
        "unresolved": [
            "actual runtime initialization and helper call results",
            "recursive up3 continuation and later full-width-word producer",
            "Pg16 upstream byte recurrence and complete table construction",
        ],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

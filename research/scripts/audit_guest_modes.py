#!/usr/bin/env python3
"""Audit preserved guest-VM transitions without executing Lua."""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"
PROBES = RESEARCH / "probes"
ARRAYS = json.loads((ARTIFACTS / "keygen_source_arrays.json").read_text())["arrays"]
MODULUS = 268435456


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def get(arrays, name: str, pc: int):
    return arrays[name][pc - 1]


def raw_blocks() -> dict[tuple[int, int], dict]:
    text = (PROBES / "raw_5.txt").read_text()
    blocks = {}
    pattern = re.compile(r"\[(\d+):(\d+) d0\]\n(.*?)(?=\n\[\d+:\d+ d0\]|\Z)", re.S)
    for mode, pc, body in pattern.findall(text):
        operations = [line.strip() for line in body.splitlines() if line.strip() and not line.strip().startswith("->")]
        blocks[(int(mode), int(pc))] = {
            "operations": operations,
            "next": re.findall(r"-> (\d+:\d+)", body),
        }
    return blocks


def raw_path_match(mode: int, path: list[int], blocks: dict) -> bool:
    for current, following in zip(path, path[1:]):
        block = blocks.get((mode, current))
        if block is None or f"{mode}:{following}" not in block["next"]:
            return False
    final = blocks.get((mode, path[-1]))
    return final is not None and any("return" in operation for operation in final["operations"])


def rewritten_operation_match(entry: dict) -> bool:
    pc = entry["pc"]
    operations = entry["raw"]["operations"]
    expected = {
        165: ["r5 = up2"],
        166: ["r3 = (245219 Mul r5)"],
        167: ["r3 = (r3 Add 39957039)"],
        168: ["r3 = (r3 Mod 268435456)"],
        169: ["up2 = r3"],
        170: ["r5 = up2"],
        171: ["r3 = (689279 Mul r5)"],
        172: ["r2 = 173"],
        173: [],
        174: ["r3 = (r3 Add 33436153)"],
        175: ["r3 = (r3 Mod 268435456)"],
        176: ["up2 = r3"],
        177: ["return"],
    }
    return operations == expected[pc]


def rewrite_overlay(arrays):
    rewritten = copy.deepcopy(arrays)
    pc = 191
    o = get(arrays, "o", pc)
    l = get(arrays, "L", pc)
    k = get(arrays, "K", pc)
    if (o, l, k, get(arrays, "q", pc)) != (105, 164, 13, 96):
        raise ValueError("unexpected mode-52 rewrite overlay")
    for d in range(1, k + 1):
        destination = l + d
        n = (o ^ d) % 128
        for name in ("o", "L", "K", "q"):
            rewritten[name][destination - 1] ^= n
    rewritten["q"][pc - 1] = 18
    return rewritten


def replay_rewritten(initial: int):
    arrays = rewrite_overlay(ARRAYS)
    x = {}
    up = {2: initial}
    pc = 165
    path = []
    while True:
        path.append(pc)
        q = get(arrays, "q", pc)
        o = get(arrays, "o", pc)
        l = get(arrays, "L", pc)
        k = get(arrays, "K", pc)
        if q == 19:
            x[o] = up.get(l)
            pc += 1
        elif q == 58:
            x[k] = o * x[l]
            pc += 1
        elif q == 69:
            x[l] = x[k] + o
            pc += 1
        elif q == 83:
            x[k] = x[l] % o
            pc += 1
        elif q == 75:
            up[l] = x[k]
            pc += 1
        elif q == 48:
            x[l] = k
            pc += 1
        elif q == 26:
            pc = o + 1
        elif q == 51:
            pc = x[l] + 1
        elif q == 1:
            return {"pair": [x.get(5), up.get(2)], "path": path}
        else:
            raise ValueError(f"unsupported rewritten opcode {q} at {pc}")


def replay_159(initial: int):
    x = {}
    up = {2: initial}
    pc = 159
    path = []
    while True:
        path.append(pc)
        q = get(ARRAYS, "q", pc)
        o = get(ARRAYS, "o", pc)
        l = get(ARRAYS, "L", pc)
        k = get(ARRAYS, "K", pc)
        if q == 10:
            x[l] = up.get(k)
            pc += 1
        elif q == 39:
            x[l] = o * x[k]
            pc += 1
        elif q == 57:
            x[k] = x[o] + l
            pc += 1
        elif q == 32:
            x[l] = x[k] % o
            pc += 1
        elif q == 94:
            up[o] = x[l]
            pc += 1
        elif q == 80:
            return {"pair": [x.get(5), up.get(2)], "path": path}
        else:
            raise ValueError(f"unsupported mode-52 opcode {q} at {pc}")


def replay_181_to_164(r15: int, initial: int):
    x = {15: r15}
    up = {2: initial}
    pc = 181
    path = []
    while True:
        path.append(pc)
        q = get(ARRAYS, "q", pc)
        o = get(ARRAYS, "o", pc)
        l = get(ARRAYS, "L", pc)
        k = get(ARRAYS, "K", pc)
        if q == 57:
            x[k] = x[o] + l
            pc += 1
        elif q == 32:
            x[l] = x[k] % o
            pc += 1
        elif q == 94:
            up[o] = x[l]
            pc += 1
        elif q == 10:
            x[l] = up.get(k)
            pc += 1
        elif q == 39:
            x[l] = o * x[k]
            pc += 1
        elif q == 8:
            x[l] = k
            pc += 1
        elif q == 29:
            pc = l + 1
        elif q == 101:
            pc = x[k] + 1
        elif q == 80:
            return {"pair": [x.get(5), up.get(2)], "path": path}
        else:
            raise ValueError(f"unsupported mode-52 opcode {q} at {pc}")


def expected_rewritten(initial: int):
    first = (245219 * initial + 39957039) % MODULUS
    second = (689279 * first + 33436153) % MODULUS
    return [first, second]


def expected_159(initial: int):
    return [initial, (765311 * initial + 110501699) % MODULUS]


def expected_181_to_164(r15: int, initial: int):
    first = (r15 + 41107069) % MODULUS
    second = (400761 * first + 193142997) % MODULUS
    third = (765311 * second + 110501699) % MODULUS
    return [second, third]


def main():
    blocks = raw_blocks()
    rewritten = rewrite_overlay(ARRAYS)
    rewrite_entries = []
    for pc in range(165, 178):
        rewrite_entries.append(
            {
                "pc": pc,
                "o": get(rewritten, "o", pc),
                "L": get(rewritten, "L", pc),
                "K": get(rewritten, "K", pc),
                "q": get(rewritten, "q", pc),
                "raw": blocks[(209, pc)],
            }
        )

    raw_rewrite_match = all(rewritten_operation_match(entry) for entry in rewrite_entries)
    dispatcher_text = (PROBES / "payload_interpreter_495136.lua").read_text()
    dispatcher_confirmed = all(
        fragment in dispatcher_text
        for fragment in ("f=L[Pg]+1", "for d=1,K[Pg],1", "q[Pg]=18", "J,Pg=L[wg],K[wg]+1")
    )
    if not raw_rewrite_match or not dispatcher_confirmed:
        raise ValueError("dispatcher or raw-CFG rewrite validation failed")

    rewritten_results = []
    for initial in (0, 1, 128508, 167496318):
        result = replay_rewritten(initial)
        if result["pair"] != expected_rewritten(initial):
            raise ValueError(f"rewritten block mismatch for {initial}")
        rewritten_results.append({"initial": initial, **result})

    results_159 = []
    for initial in (0, 1, 128508, 167496318):
        result = replay_159(initial)
        if result["pair"] != expected_159(initial):
            raise ValueError(f"mode-52 159 block mismatch for {initial}")
        results_159.append({"initial": initial, **result})

    propagation_inputs = [(0, 0), (1, 1), (19998, 53701770), (13580801720610, 53701770)]
    results_181 = []
    for r15, initial in propagation_inputs:
        result = replay_181_to_164(r15, initial)
        if result["pair"] != expected_181_to_164(r15, initial):
            raise ValueError(f"mode-52 181 block mismatch for {(r15, initial)}")
        results_181.append({"r15": r15, "initial": initial, **result})

    handoff = {
        "pc": 113,
        "o": get(ARRAYS, "o", 113),
        "K": get(ARRAYS, "K", 113),
        "L": get(ARRAYS, "L", 113),
        "q": get(ARRAYS, "q", 113),
        "raw": blocks[(114, 113)],
    }
    if (handoff["o"], handoff["K"], handoff["L"]) != (40, 75, 209) or handoff["raw"]["next"] != ["209:76"]:
        raise ValueError("mode-114 handoff mismatch")

    expected_paths = {
        "rewritten": [165, 166, 167, 168, 169, 170, 171, 172, 173, 251, 174, 175, 176, 177],
        "159": [159, 160, 161, 162, 163, 164],
        "181": [181, 182, 183, 184, 185, 186, 187, 188, 189, 190, 257, 159, 160, 161, 162, 163, 164],
    }
    if any(result["path"] != expected_paths["rewritten"] for result in rewritten_results):
        raise ValueError("rewritten path mismatch")
    if any(result["path"] != expected_paths["159"] for result in results_159):
        raise ValueError("mode-52 159 path mismatch")
    if any(result["path"] != expected_paths["181"] for result in results_181):
        raise ValueError("mode-52 181 path mismatch")
    for result in rewritten_results:
        if not raw_path_match(209, result["path"], blocks):
            raise ValueError("rewritten raw-CFG path mismatch")
        result["raw_cfg_path_match"] = True
    for result in results_159:
        if not raw_path_match(52, result["path"], blocks):
            raise ValueError("mode-52 159 raw-CFG path mismatch")
        result["raw_cfg_path_match"] = True
    for result in results_181:
        if not raw_path_match(52, result["path"], blocks):
            raise ValueError("mode-52 181 raw-CFG path mismatch")
        result["raw_cfg_path_match"] = True

    report = {
        "schema": 1,
        "scope": "offline audit of preserved guest-VM arrays and raw-5 CFGs; standalone blocks only, not a complete table replay or parity claim",
        "sources": {
            "arrays": "artifacts/keygen_source_arrays.json",
            "arrays_sha256": sha256(ARTIFACTS / "keygen_source_arrays.json"),
            "raw5": "probes/raw_5.txt",
            "raw5_sha256": sha256(PROBES / "raw_5.txt"),
            "interpreter": "probes/payload_interpreter_495136.lua",
            "interpreter_sha256": sha256(PROBES / "payload_interpreter_495136.lua"),
        },
        "mode114_handoff": handoff,
        "self_modifying_rewrite": {
            "pc": 191,
            "formula": "for d=1..K[191]: f=L[191]+d; n=(o[191] XOR d) mod 128; XOR n into o,L,K,q[f]; then q[191]=18",
            "input": {"o": 105, "L": 164, "K": 13, "q": 96},
            "entries": rewrite_entries,
            "raw_cfg_match": raw_rewrite_match,
            "dispatcher_confirmed": dispatcher_confirmed,
        },
        "standalone_replays": {
            "rewritten_209_block": {
                "formula": "first=(245219*initial+39957039) mod 268435456; second=(689279*first+33436153) mod 268435456",
                "path": expected_paths["rewritten"],
                "results": rewritten_results,
                "runtime_validated": False,
            },
            "mode52_159_block": {
                "formula": "output=(765311*initial+110501699) mod 268435456",
                "path": expected_paths["159"],
                "results": results_159,
                "runtime_validated": False,
            },
            "mode52_181_to_164_block": {
                "formula": "first=(r15+41107069) mod 268435456; second=(400761*first+193142997) mod 268435456; third=(765311*second+110501699) mod 268435456; pair=[second,third]",
                "path": expected_paths["181"],
                "results": results_181,
                "runtime_validated": False,
            },
        },
        "propagation_probe": {
            "status": "exploratory only; upstream helper calls and up3 are not modeled",
            "note": "Scratch full-VM propagation reached these block inputs, but terminal caller paths are not runtime-validated.",
            "vararg_19997_pair": [10438121, 203949200],
            "vararg_19998_pair": [128508, 211710791],
        },
        "unresolved": [
            "actual up3/up4/up6/up7 helper values and call results",
            "whether raw-5 up3 is recursive or another helper",
            "terminal caller propagation and PC-506 producer",
            "PC-1780/1781 handoff and complete 265-byte construction",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

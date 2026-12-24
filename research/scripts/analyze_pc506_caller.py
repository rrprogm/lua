#!/usr/bin/env python3
"""Extract the preserved PC-506 caller dataflow without executing Lua."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def annotated_rows():
    rows = {}
    pattern = re.compile(r"pc=\s*(\d+) idx=\s*(\d+) (LOP_\w+)\s+w=([0-9a-f]+) A=(\d+) B=(\d+) C=(\d+) aux=(\d+)(?: K\d+=.*)?$")
    for line in (ARTIFACTS / "x_proto_decoded_annotated.txt").read_text().splitlines():
        match = pattern.match(line)
        if match:
            pc, idx, opcode, word, a, b, c, aux = match.groups()
            rows[int(pc)] = {
                "pc": int(pc),
                "idx": int(idx),
                "opcode": opcode,
                "word": word,
                "A": int(a),
                "B": int(b),
                "C": int(c),
                "aux": int(aux),
            }
    return rows


def callstack_frames():
    text = (ARTIFACTS / "keygen_callstack_callstack1_62646.txt").read_text()
    frames = {}
    matches = list(re.finditer(r"FRAME (\d+) ci=\S+ proto=\S+ source=.*? sizecode=(-?\d+) savedpc=(-?\d+) base=(\d+) func=(\d+) top=(\d+)", text))
    for index, match in enumerate(matches):
        number, sizecode, savedpc, base, func, top = match.groups()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.end():end]
        registers = {int(key): int(value) for key, value in re.findall(r"^  R (\d+) (-?\d+)$", body, re.M)}
        frames[int(number)] = {
            "sizecode": int(sizecode),
            "savedpc": int(savedpc),
            "base": int(base),
            "func": int(func),
            "top": int(top),
            "registers": registers,
        }
    return frames


def setlist_events():
    text = (ARTIFACTS / "keygen_setlist_source2_62423.txt").read_text()
    events = {}
    for line in text.splitlines():
        match = re.match(r"(\d+) 506 (\d+) (-?\d+) (\d+) \S+$", line)
        if match:
            seq, key, value, count = match.groups()
            events[int(seq)] = {"pc": 506, "key": int(key), "value": int(value), "count": int(count)}
    return events


def main():
    rows = annotated_rows()
    frames = callstack_frames()
    events = setlist_events()
    expected_instructions = {
        503: ("LOP_NEWTABLE", 18),
        505: ("LOP_GETVARARGS", 19),
        506: ("LOP_SETLIST", 18),
        508: ("LOP_MOVE", 9),
        7880: ("LOP_GETUPVAL", 20),
        7881: ("LOP_GETTABLE", 19),
        7882: ("LOP_GETTABLE", 18),
        7883: ("LOP_GETUPVAL", 21),
        7884: ("LOP_GETTABLE", 20),
        7885: ("LOP_GETTABLE", 19),
        7886: ("LOP_GETUPVAL", 21),
        7887: ("LOP_GETTABLE", 20),
        7888: ("LOP_CALLFB", 18),
        7890: ("LOP_JUMP", 0),
    }
    for pc, (opcode, a) in expected_instructions.items():
        if pc not in rows or rows[pc]["opcode"] != opcode or rows[pc]["A"] != a:
            raise ValueError(f"unexpected annotated instruction at {pc}")

    frame0 = frames[0]
    frame1 = frames[1]
    if frame0["sizecode"] != 10879 or frame1["sizecode"] != 10879:
        raise ValueError("call-stack proto mismatch")
    if frame0["savedpc"] != 508 or frame1["savedpc"] != 7890:
        raise ValueError("unexpected saved PCs")
    if frame0["registers"].get(19) != 3338305603 or frame0["registers"].get(20) != 4:
        raise ValueError("frame-0 target pair mismatch")
    if frame1["registers"].get(13) != 1496 or frame1["registers"].get(19) != 3338305603 or frame1["registers"].get(20) != 4:
        raise ValueError("frame-1 caller state mismatch")
    if frames[2]["sizecode"] == frame0["sizecode"]:
        raise ValueError("frame 2 should remain a separate proto")

    if events.get(1558064, {}).get("value") != 3338305603 or events.get(1558066, {}).get("value") != 4:
        raise ValueError("SETLIST pair corroboration failed")
    key = (ARTIFACTS / "keygen_265_key_verified.bin").read_bytes()
    if key[81:85] != (3338305603).to_bytes(4, "little"):
        raise ValueError("recovered table word mismatch")

    steps = []
    for pc in range(7880, 7889):
        row = rows[pc]
        steps.append(
            {
                "pc": pc,
                "opcode": row["opcode"],
                "A": row["A"],
                "B": row["B"],
                "C": row["C"],
            }
        )
    expected_steps = [
        (7880, "LOP_GETUPVAL", 20, 7, 0),
        (7881, "LOP_GETTABLE", 19, 20, 13),
        (7882, "LOP_GETTABLE", 18, 11, 19),
        (7883, "LOP_GETUPVAL", 21, 8, 0),
        (7884, "LOP_GETTABLE", 20, 21, 13),
        (7885, "LOP_GETTABLE", 19, 11, 20),
        (7886, "LOP_GETUPVAL", 21, 31, 0),
        (7887, "LOP_GETTABLE", 20, 21, 13),
        (7888, "LOP_CALLFB", 18, 3, 1),
    ]
    actual_steps = [(step["pc"], step["opcode"], step["A"], step["B"], step["C"]) for step in steps]
    if actual_steps != expected_steps:
        raise ValueError("caller dataflow operands changed")

    report = {
        "schema": 1,
        "scope": "static PC-506 caller dataflow from preserved annotations and call-stack registers; saved-PC coordinate interpretation is evidence, not a universal mapping; runtime upvalue/table contents and parity remain unresolved",
        "upvalue_naming": "U7, U8, and U31 denote annotated proto upvalue slots 7, 8, and 31; they are not raw-CFG symbolic upN box aliases.",
        "sources": {
            "annotations": "artifacts/x_proto_decoded_annotated.txt",
            "annotations_sha256": sha256(ARTIFACTS / "x_proto_decoded_annotated.txt"),
            "callstack": "artifacts/keygen_callstack_callstack1_62646.txt",
            "callstack_sha256": sha256(ARTIFACTS / "keygen_callstack_callstack1_62646.txt"),
            "setlist_trace": "artifacts/keygen_setlist_source2_62423.txt",
            "setlist_trace_sha256": sha256(ARTIFACTS / "keygen_setlist_source2_62423.txt"),
        },
        "callstack": {
            "frame0": frame0,
            "frame1": frame1,
            "frame2": {"sizecode": frames[2]["sizecode"], "savedpc": frames[2]["savedpc"], "mapping": "excluded; different proto sizecode"},
        },
        "coordinate_evidence": {
            "model": "For frames 0 and 1, savedpc is interpreted as the annotated pc coordinate.",
            "frame0": "PC 506 SETLIST is immediately followed by PC 508 MOVE, matching savedpc=508.",
            "frame1": "PC 7888 CALLFB is immediately followed by PC 7890 JUMP, matching savedpc=7890.",
            "alternative": "The idx coordinate and frame 2 are not used as a universal mapping.",
        },
        "callee": {
            "newtable_pc": rows[503],
            "getvarargs_pc": rows[505],
            "setlist_pc": rows[506],
            "move_pc": rows[508],
            "interpretation": "GETVARARGS supplies R19/R20 to SETLIST; the following MOVE is consistent with frame 0.",
        },
        "caller_dataflow": {
            "index_register": "R13",
            "index_value": frame1["registers"][13],
            "steps": steps,
            "expression": {
                "function": "R11[U7[1496]]",
                "arg1": "R11[U8[1496]] = 3338305603",
                "arg2": "U31[1496] = 4",
                "call": "R18(R19, R20) at PC 7888",
            },
            "captured_pair": [frame1["registers"][19], frame1["registers"][20]],
        },
        "setlist_corroboration": {
            "word_event": events[1558064],
            "second_event": events[1558066],
            "recovered_table_entries": [82, 85],
            "recovered_table_word_le": key[81:85].hex(),
            "matches_callstack_pair": True,
        },
        "runtime_validated": False,
        "unresolved": [
            "contents and initialization of U7, U8, U31, and R11 at index 1496",
            "the original generator of the table entries supplying 3338305603 and 4",
            "whether the PC-coordinate saved-PC interpretation holds for every frame",
            "complete 265-byte construction and runtime producer identities",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

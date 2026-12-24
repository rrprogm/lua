#!/usr/bin/env python3
"""Extract the preserved PC-1780 nested-box write and mode-209 caller."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def annotated_rows() -> dict[int, dict]:
    pattern = re.compile(
        r"pc=\s*(\d+) idx=\s*(\d+) (LOP_\w+)\s+w=([0-9a-f]+) "
        r"A=(\d+) B=(\d+) C=(\d+) aux=(\d+)(?: K\d+=.*)?$"
    )
    rows = {}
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


def source_frame() -> dict:
    registers = {}
    values = {}
    table_sizes = {}
    locals_by_register = {}
    upvalue_names = {}
    array_values = {}
    source_pc = None
    for line in (ARTIFACTS / "keygen_source_source2_62423.txt").read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "SOURCE" and len(fields) >= 2:
            for field in fields[1:]:
                if field.startswith("pc="):
                    source_pc = int(field[3:])
        elif fields[0] == "A" and len(fields) == 3:
            values[int(fields[1])] = int(fields[2])
        elif fields[0] == "R" and len(fields) == 3:
            registers[int(fields[1])] = int(fields[2])
        elif fields[0] == "RT" and len(fields) == 4:
            table_sizes[int(fields[1])] = int(fields[3])
        elif fields[0] == "LN" and len(fields) == 3:
            locals_by_register[int(fields[1])] = fields[2]
        elif fields[0] == "UN" and len(fields) == 3:
            upvalue_names[int(fields[1])] = fields[2]
        elif fields[0] == "UA" and len(fields) == 4:
            array_values.setdefault(fields[1], {})[int(fields[2])] = int(fields[3])
    if source_pc != 1780:
        raise ValueError("unexpected source-frame PC")
    return {
        "pc": source_pc,
        "registers": registers,
        "x_values": values,
        "table_sizes": table_sizes,
        "local_registers": locals_by_register,
        "upvalue_names": upvalue_names,
        "array_values": array_values,
    }


def callstack_frames() -> dict[int, dict]:
    text = (ARTIFACTS / "keygen_callstack_callstack1_62646.txt").read_text()
    matches = list(
        re.finditer(
            r"FRAME (\d+) ci=\S+ proto=\S+ source=.*? sizecode=(-?\d+) "
            r"savedpc=(-?\d+) base=(\d+) func=(\d+) top=(\d+)",
            text,
        )
    )
    frames = {}
    for index, match in enumerate(matches):
        number, sizecode, savedpc, base, func, top = match.groups()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        body = text[match.end() : end]
        registers = {
            int(key): int(value)
            for key, value in re.findall(r"^  R (\d+) (-?\d+)$", body, re.M)
        }
        frames[int(number)] = {
            "sizecode": int(sizecode),
            "savedpc": int(savedpc),
            "base": int(base),
            "func": int(func),
            "top": int(top),
            "registers": registers,
        }
    return frames


def require_rows(rows: dict[int, dict], expected: dict[int, tuple]) -> None:
    for pc, (opcode, a, b, c) in expected.items():
        row = rows.get(pc)
        if row is None or (row["opcode"], row["A"], row["B"], row["C"]) != (opcode, a, b, c):
            raise ValueError(f"unexpected annotated instruction at {pc}")


def main() -> None:
    rows = annotated_rows()
    frame = source_frame()
    arrays_document = json.loads((ARTIFACTS / "keygen_source_arrays.json").read_text())
    arrays = arrays_document["arrays"]
    frames = callstack_frames()
    interpreter = (RESEARCH / "probes/payload_interpreter_494798.lua").read_text()

    require_rows(
        rows,
        {
            1769: ("LOP_MOD", 19, 20, 21),
            1770: ("LOP_SETTABLE", 19, 11, 18),
            1772: ("LOP_GETUPVAL", 18, 10, 0),
            1773: ("LOP_GETUPVAL", 20, 7, 0),
            1774: ("LOP_GETTABLE", 19, 20, 13),
            1775: ("LOP_GETTABLE", 9, 18, 19),
            1776: ("LOP_GETTABLEN", 18, 9, 4),
            1777: ("LOP_GETTABLEN", 19, 9, 3),
            1778: ("LOP_GETUPVAL", 22, 9, 0),
            1779: ("LOP_GETTABLE", 21, 22, 13),
            1780: ("LOP_GETTABLE", 20, 11, 21),
            1781: ("LOP_SETTABLE", 20, 18, 19),
            1782: ("LOP_ADDK", 13, 13, 2),
            1783: ("LOP_JUMPBACK", 0, 101, 249),
            7880: ("LOP_GETUPVAL", 20, 7, 0),
            7881: ("LOP_GETTABLE", 19, 20, 13),
            7882: ("LOP_GETTABLE", 18, 11, 19),
            7883: ("LOP_GETUPVAL", 21, 8, 0),
            7884: ("LOP_GETTABLE", 20, 21, 13),
            7885: ("LOP_GETTABLE", 19, 11, 20),
            7886: ("LOP_GETUPVAL", 21, 31, 0),
            7887: ("LOP_GETTABLE", 20, 21, 13),
            7888: ("LOP_CALLFB", 18, 3, 1),
        },
    )

    registers = frame["registers"]
    values = frame["x_values"]
    if frame["local_registers"].get(11) != "X" or frame["local_registers"].get(13) != "Pg":
        raise ValueError("source-frame local names changed")
    if frame["upvalue_names"].get(7) != "L" or frame["upvalue_names"].get(8) != "K" or frame["upvalue_names"].get(9) != "q" or frame["upvalue_names"].get(10) != "R" or frame["upvalue_names"].get(31) != "O":
        raise ValueError("source-frame upvalue names changed")
    if (registers.get(13), registers.get(15), registers.get(17)) != (144, 114, 0):
        raise ValueError("unexpected PC-1780 mode/register state")
    if (values.get(3), values.get(5), registers.get(19), registers.get(21)) != (21864056, 122146949, 129, 3):
        raise ValueError("unexpected PC-1780 value state")

    pg = registers[13]
    expected_entries = {"o": 0, "L": 2, "K": 0, "q": 3}
    actual_entries = {name: arrays[name][pg - 1] for name in expected_entries}
    if actual_entries != expected_entries:
        raise ValueError("live array entries at Pg=144 changed")
    for name in ("o", "L", "K", "q"):
        preserved = frame["array_values"].get(name, {})
        if [preserved.get(index) for index in range(1, 258)] != arrays[name]:
            raise ValueError(f"preserved {name} array mismatch")

    frame0 = frames[0]
    frame1 = frames[1]
    if frame0["sizecode"] != 10879 or frame1["sizecode"] != 10879:
        raise ValueError("call-stack proto mismatch")
    if (frame0["savedpc"], frame1["savedpc"]) != (508, 7890):
        raise ValueError("unexpected saved PCs")
    if (frame0["registers"].get(13), frame0["registers"].get(15), frame0["registers"].get(17)) != (1, 114, 27):
        raise ValueError("unexpected callee mode state")
    if (frame1["registers"].get(13), frame1["registers"].get(15), frame1["registers"].get(17)) != (1496, 209, 22):
        raise ValueError("unexpected caller mode state")
    if [frame0["registers"].get(19), frame0["registers"].get(20)] != [3338305603, 4]:
        raise ValueError("callee captured pair changed")
    if [frame1["registers"].get(19), frame1["registers"].get(20)] != [3338305603, 4]:
        raise ValueError("caller captured pair changed")

    source_needles = {
        "mode114_y0": "f=R[L[Pg]];f[5][f[4]]=X[q[Pg]]",
        "mode114_y1": "X[K[Pg]]=X[L[Pg]]%q[Pg]",
        "mode114_y27": "f,n={...},K[Pg];k(f,1,L[Pg],n,X)",
        "mode209_y22": "X[L[Pg]](X[K[Pg]],O[Pg])",
    }
    for name, needle in source_needles.items():
        if interpreter.count(needle) != 1:
            raise ValueError(f"dispatcher source missing {name}")

    sequence = [rows[pc] for pc in range(1772, 1784)]
    caller_steps = [rows[pc] for pc in range(7880, 7889)]
    report = {
        "schema": 1,
        "scope": "static PC-1780/PC-1781 nested-box handoff and mode-209 caller opcode from preserved evidence; runtime table identities, Pg=1496 overlay contents, original value producer, and parity remain unresolved",
        "sources": {
            "annotations": "artifacts/x_proto_decoded_annotated.txt",
            "annotations_sha256": sha256(ARTIFACTS / "x_proto_decoded_annotated.txt"),
            "source_frame": "artifacts/keygen_source_source2_62423.txt",
            "source_frame_sha256": sha256(ARTIFACTS / "keygen_source_source2_62423.txt"),
            "arrays": "artifacts/keygen_source_arrays.json",
            "arrays_sha256": sha256(ARTIFACTS / "keygen_source_arrays.json"),
            "callstack": "artifacts/keygen_callstack_callstack1_62646.txt",
            "callstack_sha256": sha256(ARTIFACTS / "keygen_callstack_callstack1_62646.txt"),
            "interpreter": "probes/payload_interpreter_494798.lua",
            "interpreter_sha256": sha256(RESEARCH / "probes/payload_interpreter_494798.lua"),
        },
        "operand_convention": {
            "settable": "R[A] is the value, R[B] is the destination table, and R[C] is the key: R[B][R[C]] = R[A]",
            "gettablen": "R[A] = R[B][C + 1]",
            "corroboration": "PC 1769 computes R19=R20%R21 and PC 1770 stores it through R11/R18, matching the preserved mode-114 y=1 source X[K[Pg]]=X[L[Pg]]%q[Pg].",
            "source_needles": source_needles,
        },
        "annotated_sequence": sequence,
        "source_frame": {
            "pc": frame["pc"],
            "registers": {str(key): value for key, value in sorted(registers.items())},
            "x_values": {str(key): value for key, value in sorted(values.items())},
            "table_sizes": {str(key): value for key, value in sorted(frame["table_sizes"].items())},
            "local_registers": {str(key): value for key, value in sorted(frame["local_registers"].items())},
            "array_entries_at_pg": {str(pg): actual_entries},
            "array_cross_check": {
                name: {"entries": len(arrays[name]), "matches_source_frame": True}
                for name in ("o", "L", "K", "q")
            },
        },
        "decoded_handoff": {
            "mode": 114,
            "pg": pg,
            "opcode": 0,
            "upvalue_R_slot": 10,
            "f": "U10[L[144]] = U10[2]",
            "destination": "f[5]",
            "key": "f[4] = 129",
            "value": "X[q[144]] = X[3] = 21864056",
            "write": "f[5][129] = 21864056",
            "register_after_pc_1780": {"R20": 21864056},
            "first_result_remaining_in_X5": 122146949,
            "pg_after_pc_1782": registers[13] + 2,
            "runtime_table_identity_recovered": False,
        },
        "caller": {
            "mode": 209,
            "pg": 1496,
            "opcode": 22,
            "source_expression": "X[L[1496]](X[K[1496]], O[1496])",
            "annotated_expression": "R11[U7[1496]](R11[U8[1496]], U31[1496])",
            "captured_arguments": [3338305603, 4],
            "steps": caller_steps,
            "callee_mode": 114,
            "callee_pg": 1,
            "callee_opcode": 27,
            "callee_source_expression": "f,n={...},K[1]; k(f,1,L[1],n,X)",
            "runtime_overlay_values_recovered": False,
        },
        "callstack": {
            "frame0": frame0,
            "frame1": frame1,
            "frame2": {"sizecode": frames[2]["sizecode"], "savedpc": frames[2]["savedpc"], "mapping": "excluded; different proto sizecode"},
        },
        "unresolved": [
            "runtime identities and contents of U10[2], f[5], and the destination table",
            "contents and initialization of L[1496], K[1496], O[1496], and X[L[1496]]",
            "the original producer of the captured (word, 4) inputs",
            "complete 265-byte construction and encoder randomness",
        ],
        "runtime_validated": False,
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

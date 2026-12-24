#!/usr/bin/env python3
"""Extract pointer-free upvalue and local-slot names from preserved frames."""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"
EXPECTED_NAMES = [
    "z", "c", "n", "J", "w", "y", "o", "L", "K", "q", "R", "S",
    "r", "s", "m", "P", "Z", "E", "g", "e", "G", "k", "N", "_",
    "v", "d", "D", "j", "b", "l", "B", "O",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    source_path = ARTIFACTS / "keygen_source_source2_62423.txt"
    annotation_path = ARTIFACTS / "x_proto_decoded_annotated.txt"
    arrays_path = ARTIFACTS / "keygen_source_arrays.json"
    outer_path = RESEARCH / "probes/payload_interpreter_494798.lua"

    names: dict[int, str] = {}
    numbers: dict[int, int] = {}
    array_sizes: dict[int, int] = {}
    locals_by_register: dict[int, str] = {}
    array_values: dict[str, dict[int, int]] = {}
    for line in source_path.read_text().splitlines():
        fields = line.split()
        if not fields:
            continue
        if fields[0] == "UN" and len(fields) == 3:
            names[int(fields[1])] = fields[2]
        elif fields[0] == "UNUM" and len(fields) == 3:
            numbers[int(fields[1])] = int(fields[2])
        elif fields[0] == "UT" and len(fields) == 4:
            array_sizes[int(fields[1])] = int(fields[3])
        elif fields[0] == "LN" and len(fields) == 3:
            locals_by_register[int(fields[1])] = fields[2]
        elif fields[0] == "UA" and len(fields) == 4:
            array_values.setdefault(fields[1], {})[int(fields[2])] = int(fields[3])

    if [names.get(slot) for slot in range(32)] != EXPECTED_NAMES:
        raise ValueError("upvalue slot names do not match the preserved frame")
    if numbers != {2: 16, 3: 1, 4: 114}:
        raise ValueError("unexpected initial scalar upvalues")

    first_use: dict[int, int] = {}
    instruction_pattern = re.compile(r"pc=\s*(\d+).*LOP_GETUPVAL.*B=(\d+)")
    for line in annotation_path.read_text().splitlines():
        match = instruction_pattern.search(line)
        if match:
            pc, slot = map(int, match.groups())
            first_use.setdefault(slot, pc)
    if set(first_use) != set(range(32)):
        raise ValueError("annotated proto does not use every upvalue slot")

    arrays = json.loads(arrays_path.read_text())["arrays"]
    for name in ("o", "L", "K", "q"):
        preserved = array_values.get(name, {})
        if [preserved.get(index) for index in range(1, 258)] != arrays[name]:
            raise ValueError(f"preserved {name} array mismatch")

    upvalues = []
    for slot in range(32):
        item = {
            "slot": slot,
            "name": names[slot],
            "first_annotated_pc": first_use[slot],
        }
        if slot in numbers:
            item["initial_number"] = numbers[slot]
        if slot in array_sizes:
            item["array_size"] = array_sizes[slot]
        upvalues.append(item)

    report = {
        "schema": 1,
        "scope": "Pointer-free names and metadata from one preserved source-frame dump; runtime table contents at index 1496 remain unresolved",
        "sources": {
            "source_frame": "artifacts/keygen_source_source2_62423.txt",
            "source_frame_sha256": sha256(source_path),
            "annotations": "artifacts/x_proto_decoded_annotated.txt",
            "annotations_sha256": sha256(annotation_path),
            "arrays": "artifacts/keygen_source_arrays.json",
            "arrays_sha256": sha256(arrays_path),
            "outer_source": "probes/payload_interpreter_494798.lua",
            "outer_source_sha256": sha256(outer_path),
        },
        "upvalues": upvalues,
        "local_registers": {str(register): name for register, name in sorted(locals_by_register.items())},
        "caller_symbolic_mapping": {
            "R11": locals_by_register.get(11),
            "U7": names[7],
            "U8": names[8],
            "U31": names[31],
            "function": "X[L[1496]]",
            "arg1": "X[K[1496]]",
            "arg2": "O[1496]",
            "captured_values": [3338305603, 4],
            "runtime_values_recovered": False,
        },
        "array_cross_check": {
            name: {"entries": len(arrays[name]), "matches_source_frame": True}
            for name in ("o", "L", "K", "q")
        },
        "notes": [
            "UN and LN records are direct preserved frame metadata, not inferred from pointer reuse.",
            "The annotated first-use PCs are included as an independent slot-use check.",
            "No runtime pointers are included, and no value at index 1496 is inferred.",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

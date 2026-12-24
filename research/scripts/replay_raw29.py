#!/usr/bin/env python3
"""Replay the preserved raw-29 buffer transform against portable evidence."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def raw29_transform(data: bytes, xor_constant: int, adjusted_initial: int) -> bytes:
    state = (xor_constant + adjusted_initial) & 255
    output = bytearray()
    for value in data:
        state = (133 * state + 15) & 255
        output.append(value ^ xor_constant ^ state)
    return bytes(output)


def legacy_transform(data: bytes, key: int, y: int, initial: int) -> bytes:
    state = initial
    output = bytearray()
    for value in data:
        state = (15 + 133 * state) & 255
        output.append(value ^ key ^ state ^ y)
    return bytes(output)


def results_hash(rows: list[dict]) -> str:
    canonical = json.dumps(rows, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(canonical).hexdigest()


def source_hash(path: Path) -> dict:
    return {"path": str(path.relative_to(RESEARCH)), "sha256": sha256(path)}


def replay_reduced_entry(entry: dict, match: dict, solution: dict, source: bytes) -> dict:
    data = source[entry["data_offset"] : entry["data_end"]]
    expected = bytes.fromhex(match["plaintext_hex"])
    xor_constant = solution["t"]
    adjusted = (solution["c0"] - xor_constant) & 255
    actual = raw29_transform(data, xor_constant, adjusted)
    if actual != expected:
        raise ValueError(f"raw-29 mismatch at header {entry.get('header_offset')}")
    return {
        "header_offset": entry.get("header_offset"),
        "c0": solution["c0"],
        "t": xor_constant,
        "adjusted_initial": adjusted,
        "output_sha256": hashlib.sha256(actual).hexdigest(),
    }


def replay_archive_records(source: bytes) -> dict:
    report = json.loads((ARTIFACTS / "archive_record_map.json").read_text())
    rows = []
    for record in report["records"]:
        if "parameters" not in record:
            continue
        parameters = record["parameters"]
        data = source[record["data_offset"] : record["data_end"]]
        key = parameters["K"]
        y = parameters["y"]
        initial = parameters["c0"]
        xor_constant = key ^ y
        adjusted = (initial - xor_constant) & 255
        actual = raw29_transform(data, xor_constant, adjusted)
        legacy = legacy_transform(data, key, y, initial)
        if actual != legacy or hashlib.sha256(actual).hexdigest() != record["plaintext_sha256"]:
            raise ValueError(f"archive raw-29 mismatch at header {record['header_offset']}")
        rows.append(
            {
                "header_offset": record["header_offset"],
                "K": key,
                "y": y,
                "c0": initial,
                "t": xor_constant,
                "adjusted_initial": adjusted,
                "output_sha256": hashlib.sha256(actual).hexdigest(),
            }
        )
    if len(rows) != 389 or report["ambiguous_run_count"] != 3:
        raise ValueError("unexpected archive record counts")
    return {
        "record_count": len(rows),
        "ambiguous_records_excluded": report["ambiguous_run_count"],
        "mismatch_count": 0,
        "results_sha256": results_hash(rows),
    }


def replay_entry_group(entries: list[dict], source: bytes) -> dict:
    rows = []
    for entry in entries:
        for match in entry.get("matches", []):
            if "plaintext_hex" not in match:
                continue
            for solution in match.get("solutions", []):
                if "c0" not in solution or "t" not in solution:
                    continue
                rows.append(replay_reduced_entry(entry, match, solution, source))
    return {
        "entry_count": len(entries),
        "solution_replay_count": len(rows),
        "mismatch_count": 0,
        "results_sha256": results_hash(rows),
    }


def main() -> None:
    source_path = ARTIFACTS / "large_buffer_copy_source.bin"
    source = source_path.read_bytes()
    ur_input = (ARTIFACTS / "ur_input_2087.bin").read_bytes()
    ur_expected = (ARTIFACTS / "recovered_2087.bin").read_bytes()
    if ur_input != source[173441 : 173441 + len(ur_input)]:
        raise ValueError("ur input is not the preserved source slice")

    expanded = json.loads((ARTIFACTS / "expanded_string_recovery.json").read_text())
    binary = expanded["binary_records"][0]
    ur_rows = []
    for solution in binary["solutions"]:
        xor_constant = solution["t"]
        adjusted = (solution["c0"] - xor_constant) & 255
        actual = raw29_transform(ur_input, xor_constant, adjusted)
        legacy = legacy_transform(ur_input, xor_constant, 0, solution["c0"])
        if actual != ur_expected or actual != legacy:
            raise ValueError("known ur raw-29 replay mismatch")
        ur_rows.append(
            {
                "c0": solution["c0"],
                "t": xor_constant,
                "adjusted_initial": adjusted,
                "output_sha256": hashlib.sha256(actual).hexdigest(),
                "matches_recovered_2087": True,
            }
        )
    if len(ur_rows) != 2 or {row["adjusted_initial"] for row in ur_rows} != {192}:
        raise ValueError("unexpected ur equivalent representations")

    nonwrite = json.loads((ARTIFACTS / "nonwrite_recovery.json").read_text())
    contiguous = json.loads((ARTIFACTS / "contiguous_archive_chains.json").read_text())
    contiguous_entries = []
    for chain in contiguous["chains"]:
        contiguous_entries.extend(chain["entries"])

    archive = replay_archive_records(source)
    groups = {
        "nonwrite": replay_entry_group(nonwrite["entries"], source),
        "expanded": replay_entry_group(expanded["entries"] + expanded["binary_records"], source),
        "contiguous": replay_entry_group(contiguous_entries, source),
    }
    expected_counts = {"nonwrite": 96, "expanded": 742, "contiguous": 1238}
    for name, count in expected_counts.items():
        if groups[name]["solution_replay_count"] != count:
            raise ValueError(f"unexpected {name} replay count")

    report = {
        "schema": 1,
        "scope": "raw-29 buffer-transform replay using reduced (c0,t=K XOR y) representations; original K/y parameter pairs and encoder randomness are not recovered",
        "sources": [
            source_hash(source_path),
            source_hash(ARTIFACTS / "archive_record_map.json"),
            source_hash(ARTIFACTS / "nonwrite_recovery.json"),
            source_hash(ARTIFACTS / "expanded_string_recovery.json"),
            source_hash(ARTIFACTS / "contiguous_archive_chains.json"),
            source_hash(ARTIFACTS / "ur_input_2087.bin"),
            source_hash(ARTIFACTS / "recovered_2087.bin"),
        ],
        "model": {
            "initial_state": "s0=(t+adjusted_initial) mod 256",
            "recurrence": "s=(133*s+15) mod 256 before each output byte",
            "output": "output_byte=input_byte XOR t XOR s",
            "mapping": "t=K XOR y; adjusted_initial=(c0-t) mod 256",
            "legacy_equivalence": "raw29_transform(data,t,(c0-t) mod 256) == legacy_transform(data,K,y,c0) when t=K XOR y",
            "original_parameter_pairs_recovered": False,
        },
        "known_ur": {
            "source_offset": 173441,
            "length": len(ur_input),
            "input_sha256": hashlib.sha256(ur_input).hexdigest(),
            "expected_sha256": hashlib.sha256(ur_expected).hexdigest(),
            "solution_replay_count": len(ur_rows),
            "solutions": ur_rows,
        },
        "archive_records": archive,
        "entry_groups": groups,
        "total_solution_replays": len(ur_rows) + archive["record_count"] + sum(group["solution_replay_count"] for group in groups.values()),
        "total_mismatches": 0,
        "runtime_validated": False,
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

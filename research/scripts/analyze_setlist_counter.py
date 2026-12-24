#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import struct
from collections import Counter
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"
SOURCE = ARTIFACTS / "keygen_setlist_source2_62423.txt"


def read_rows():
    rows = []
    for line in SOURCE.read_text().splitlines():
        fields = line.split()
        if len(fields) < 6:
            continue
        try:
            rows.append(
                {
                    "seq": int(fields[0]),
                    "pc": int(fields[1]),
                    "key": int(fields[2]),
                    "value": int(fields[3]),
                    "count": int(fields[4]),
                    "pointer": int(fields[5], 16),
                }
            )
        except ValueError:
            continue
    return rows


def longest_counter_run(rows):
    candidates = [row for row in rows if row["count"] == 1]
    runs = []
    current = []
    for row in candidates:
        if current:
            previous = current[-1]
            if row["value"] != previous["value"] + 1 or row["seq"] - previous["seq"] > 100:
                runs.append(current)
                current = []
        current.append(row)
    if current:
        runs.append(current)
    if not runs:
        raise ValueError("no singleton runs")
    return max(runs, key=len)


def raw18(data):
    value = 2166136261
    for byte in data:
        value = ((value ^ byte) * 16777619) & 0xFFFFFFFF
    return value ^ 1902236191


def main():
    rows = read_rows()
    run = longest_counter_run(rows)
    values = [row["value"] for row in run]
    if values != list(range(1, 19999)):
        raise ValueError(f"unexpected counter run: {len(values)} values")
    first_word = next(row for row in rows if row["seq"] > run[-1]["seq"])
    if (first_word["key"], first_word["value"], first_word["count"]) != (1, 21864056, 2):
        raise ValueError(f"unexpected following row: {first_word}")
    second_word = next(row for row in rows if row["seq"] > first_word["seq"])
    if (second_word["key"], second_word["value"], second_word["count"]) != (2, 4, 2):
        raise ValueError(f"unexpected following pair row: {second_word}")

    arrays = json.loads((ARTIFACTS / "keygen_source_arrays.json").read_text())["arrays"]
    terminal = [arrays["q"][25 - 1], arrays["q"][108 - 1]]
    if terminal != [19997, 19998]:
        raise ValueError(f"unexpected raw-5 terminals: {terminal}")

    sequence = list(range(1, 19999))
    encodings = {
        "u32le": b"".join(struct.pack("<I", value) for value in sequence),
        "u32be": b"".join(struct.pack(">I", value) for value in sequence),
        "u16le": b"".join(struct.pack("<H", value) for value in sequence),
        "u16be": b"".join(struct.pack(">H", value) for value in sequence),
        "byte_mod256": bytes(value & 255 for value in sequence),
        "decimal_comma": ",".join(map(str, sequence)).encode(),
        "decimal_newline": "\n".join(map(str, sequence)).encode(),
        "decimal_concat": "".join(map(str, sequence)).encode(),
    }
    key = (ARTIFACTS / "keygen_265_key_verified.bin").read_bytes()
    targets = set()
    for first, last, count in ((1, 4, 1), (82, 129, 12), (130, 149, 5), (175, 222, 12), (229, 264, 9)):
        data = key[first - 1:last]
        for index in range(count):
            targets.add(int.from_bytes(data[index * 4:index * 4 + 4], "little"))
    hash_probe = []
    for name, data in encodings.items():
        output = raw18(data)
        hash_probe.append({"encoding": name, "bytes": len(data), "output": output, "target_match": output in targets})
    if any(item["target_match"] for item in hash_probe):
        raise ValueError("unexpected raw-18 target match")

    deltas = Counter(run[index + 1]["seq"] - run[index]["seq"] for index in range(len(run) - 1))
    canonical = json.dumps(values, separators=(",", ":")).encode()
    report = {
        "schema": 1,
        "scope": "Exact PC-506 singleton-run evidence only; not proof of the up3 target, self-recursion, or byte-for-byte parity",
        "source": "artifacts/keygen_setlist_source2_62423.txt",
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "run": {
            "event_count": len(run),
            "first_seq": run[0]["seq"],
            "last_seq": run[-1]["seq"],
            "first_value": values[0],
            "last_value": values[-1],
            "values_are_exact_1_through_19998": True,
            "values_sha256": hashlib.sha256(canonical).hexdigest(),
            "seq_delta_counts": {str(key): value for key, value in sorted(deltas.items())},
        },
        "following_event": {
            "seq": first_word["seq"],
            "key": first_word["key"],
            "value": first_word["value"],
            "count": first_word["count"],
            "next_key": second_word["key"],
            "next_value": second_word["value"],
            "next_count": second_word["count"],
            "seq_gap_from_counter_run": first_word["seq"] - run[-1]["seq"],
        },
        "raw5_correlation": {
            "terminal_comparisons": terminal,
            "increment_operation": "r5 = r15 + 1",
            "call_operation": "call r3(r5); result is stored in a temporary",
            "interpretation": "The singleton domain matches the preserved raw-5 terminal comparisons and is consistent with an indexed continuation. It does not identify up3 or prove self-recursion.",
        },
        "raw18_sequence_probe": {
            "scope": "Negative probe only; the verified raw-18 hash was not a producer of the recovered words for these encodings",
            "results": hash_probe,
        },
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

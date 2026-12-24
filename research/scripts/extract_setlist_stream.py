#!/usr/bin/env python3
"""Extract the preserved PC-506 output stream without runtime pointers."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"


def read_rows():
    rows = []
    for line in (ARTIFACTS / "keygen_setlist_source2_62423.txt").read_text().splitlines():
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


def main():
    summary = json.loads((ARTIFACTS / "keygen_construction_summary.json").read_text())
    key = (ARTIFACTS / "keygen_265_key_verified.bin").read_bytes()
    serialization = summary["serialization"]

    expected_words = []
    word_locations = []
    for run in serialization["word_runs"]:
        first, last = run["first"], run["last"]
        data = key[first - 1 : last]
        if len(data) != run["words"] * 4:
            raise ValueError(f"invalid word run {run}")
        for index in range(run["words"]):
            entry = first + index * 4
            word = int.from_bytes(data[index * 4 : index * 4 + 4], "little")
            expected_words.append(word)
            word_locations.append((entry, entry + 3, word))

    expected_bytes = []
    byte_locations = []
    for run in serialization["byte_runs"]:
        for entry in range(run["first"], run["last"] + 1):
            expected_bytes.append(key[entry - 1])
            byte_locations.append((entry, key[entry - 1]))

    rows = read_rows()
    by_pointer = defaultdict(list)
    for row in rows:
        by_pointer[row["pointer"]].append(row)

    candidates = []
    for group in by_pointer.values():
        pair = [row for row in group if row["count"] == 2]
        if len(pair) != 2 or {row["key"] for row in pair} != {1, 2}:
            continue
        pair.sort(key=lambda row: row["key"])
        if pair[1]["value"] != 4:
            continue
        candidates.append({"seq": min(row["seq"] for row in pair), "value": pair[0]["value"]})
    candidates.sort(key=lambda item: item["seq"])

    first_seq = candidates[0]["seq"]
    last_seq = candidates[-1]["seq"]
    byte_events = []
    byte_index = 0
    for row in rows:
        if byte_index >= len(expected_bytes):
            break
        if not (first_seq < row["seq"] < last_seq) or row["count"] != 1:
            continue
        if row["value"] == expected_bytes[byte_index]:
            entry, value = byte_locations[byte_index]
            byte_events.append({"seq": row["seq"], "value": value, "table_entry": entry})
            byte_index += 1
    if byte_index != len(expected_bytes):
        raise ValueError(f"matched {byte_index} of {len(expected_bytes)} byte events")

    expected_index = 0
    for candidate in candidates:
        candidate["matched_recovered_word"] = False
        candidate["table_entry"] = None
        if expected_index < len(expected_words) and candidate["value"] == expected_words[expected_index]:
            entry, end, _ = word_locations[expected_index]
            candidate["matched_recovered_word"] = True
            candidate["table_entry"] = entry
            candidate["table_entry_end"] = end
            expected_index += 1
    if expected_index != len(expected_words):
        raise ValueError(f"matched {expected_index} of {len(expected_words)} words")

    ordered = []
    for candidate in candidates:
        ordered.append(
            {
                "seq": candidate["seq"],
                "kind": "word_candidate",
                "value": candidate["value"],
                "table_entry": candidate["table_entry"],
                "matched_recovered_word": candidate["matched_recovered_word"],
            }
        )
    for event in byte_events:
        ordered.append({"seq": event["seq"], "kind": "byte", "value": event["value"], "table_entry": event["table_entry"]})
    ordered.sort(key=lambda event: event["seq"])

    canonical = json.dumps(ordered, sort_keys=True, separators=(",", ":")).encode()
    report = {
        "schema": 1,
        "scope": "PC-506 SETLIST output evidence only; not a producer identification or parity claim",
        "source": "artifacts/keygen_setlist_source2_62423.txt",
        "word_candidate_count": len(candidates),
        "matched_word_count": expected_index,
        "byte_event_count": len(byte_events),
        "unmatched_word_candidates": [
            {"seq": item["seq"], "value": item["value"]}
            for item in candidates
            if not item["matched_recovered_word"]
        ],
        "word_candidates": candidates,
        "byte_events": byte_events,
        "ordered_events": ordered,
        "ordered_events_sha256": hashlib.sha256(canonical).hexdigest(),
        "notes": [
            "The 39 recovered words occur as (word, 4) tables in serialization order.",
            "One additional (4, 4) candidate occurs between word runs and is retained as unmatched evidence.",
            "All 108 singleton byte events match the recovered Pg16 byte runs in order.",
            "Runtime pointers are deliberately excluded.",
        ],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

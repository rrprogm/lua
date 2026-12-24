#!/usr/bin/env python3
"""Replay the preserved raw-9 serializer against the PC-506 event stream.

This validates little-endian serialization of the preserved inputs. It does not
identify the producer of those inputs, establish the runtime caller, or claim
byte-for-byte parity with Luraph.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from raw_cfg_replay import RawCFG


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"


def main() -> None:
    stream = json.loads((ARTIFACTS / "keygen_setlist_stream.json").read_text())
    expected = (ARTIFACTS / "keygen_265_key_verified.bin").read_bytes()
    output: dict[int, int] = {}
    records = []

    for event in stream["ordered_events"]:
        if event["kind"] == "word_candidate" and not event.get("matched_recovered_word", False):
            continue
        entry = event.get("table_entry")
        if entry is None:
            continue
        count = 4 if event["kind"] == "word_candidate" else 1
        value = event["value"]
        start = entry - 1

        replay = RawCFG(9, 14, vararg=[value, count])
        replay.R = {index: 0 for index in range(100)}
        replay.U = {index: 0 for index in range(100)}
        replay.U[1] = start
        replay.U[2] = output
        result = replay.run(114, 1, limit=2000)

        actual = bytes(int(output[index]) & 255 for index in range(entry, entry + count))
        wanted = expected[entry - 1:entry - 1 + count]
        if actual != wanted or replay.U[1] != entry - 1 + count:
            raise ValueError(f"serializer mismatch at sequence {event['seq']}: {actual.hex()} != {wanted.hex()}")
        expected_steps = 343 if count == 4 else 151
        if len(replay.path) != expected_steps or result["return"] != "return":
            raise ValueError(f"unexpected raw-9 path at sequence {event['seq']}: {len(replay.path)}")
        records.append(
            {
                "seq": event["seq"],
                "kind": event["kind"],
                "value": value,
                "table_entry": entry,
                "byte_count": count,
                "output_hex": actual.hex(),
                "final_up1": replay.U[1],
                "steps": len(replay.path),
            }
        )

    covered = set()
    for record in records:
        covered.update(range(record["table_entry"], record["table_entry"] + record["byte_count"]))
    if covered != set(range(1, 265)):
        raise ValueError("serializer replay does not cover entries 1..264")

    produced = bytes(int(output[index]) & 255 for index in range(1, 265))
    if produced != expected[:264]:
        raise ValueError("serializer output does not match the recovered table prefix")

    report = {
        "schema": 1,
        "scope": "raw-9 serialization replay only; input-value producer, runtime caller, and parity remain unresolved",
        "source": "probes/raw_9.txt and artifacts/keygen_setlist_stream.json",
        "raw_cfg": {
            "prototype": 9,
            "entry": [114, 1],
            "computed_dispatch_register": 14,
            "return": [52, 90],
        },
        "initialization": {
            "registers": "R[0..99] = 0",
            "upvalues": "U[0..99] = 0 except up1 = table_entry - 1 and up2 = shared output table",
            "varargs": "[value, 4] for words and [value, 1] for singleton bytes",
        },
        "event_count": len(records),
        "word_event_count": sum(record["kind"] == "word_candidate" for record in records),
        "byte_event_count": sum(record["kind"] == "byte" for record in records),
        "matched_event_count": len(records),
        "covered_entries": [1, 264],
        "uncovered_entries": [265],
        "unmatched_word_candidates": stream["unmatched_word_candidates"],
        "output_sha256_entries_1_264": hashlib.sha256(produced).hexdigest(),
        "expected_sha256_entries_1_264": hashlib.sha256(expected[:264]).hexdigest(),
        "records": records,
    }
    (ARTIFACTS / "raw9_serializer_replay.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({key: value for key, value in report.items() if key != "records"}, indent=2))


if __name__ == "__main__":
    main()

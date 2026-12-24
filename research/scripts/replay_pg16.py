#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESEARCH = ROOT / "research"
sys.path.insert(0, str(RESEARCH / "scripts"))

from raw_cfg_replay import RawCFG


def main() -> None:
    artifacts = RESEARCH / "artifacts"
    stream = json.loads((artifacts / "keygen_setlist_stream.json").read_text())
    key = (artifacts / "keygen_265_key_verified.bin").read_bytes()
    events = stream["byte_events"]
    runs = []
    for event in events:
        if not runs or event["table_entry"] != runs[-1][-1]["table_entry"] + 1:
            runs.append([])
        runs[-1].append(event)

    report_runs = []
    report_events = []
    for run in runs:
        first_entry = run[0]["table_entry"]
        up1 = first_entry - 1
        up2 = {}
        initial_up1 = up1
        run_events = []
        for event in run:
            guest = RawCFG(11, 6, vararg=event["value"], initial={"up1": up1, "up2": up2})
            guest.run(114, 25, limit=100)
            if guest.path[-1] != (52, 28):
                raise ValueError(f"unexpected Pg16 return path at {event['seq']}: {guest.path[-1]}")
            up1 = guest.U[1]
            up2 = guest.U[2]
            entry = event["table_entry"]
            written = up2.get(entry)
            if up1 != entry or written != event["value"] % 256:
                raise ValueError(f"Pg16 mismatch at {event['seq']}: up1={up1}, written={written}")
            if written != key[entry - 1]:
                raise ValueError(f"Pg16 recovered-byte mismatch at {event['seq']}")
            row = {
                "seq": event["seq"],
                "input": event["value"],
                "entry": entry,
                "written": written,
                "up1": up1,
                "steps": len(guest.path),
            }
            run_events.append(row)
            report_events.append(row)
        report_runs.append(
            {
                "first_entry": first_entry,
                "last_entry": run[-1]["table_entry"],
                "event_count": len(run),
                "initial_up1_validation_input": initial_up1,
                "final_up1": up1,
                "matched_events": len(run_events),
            }
        )

    canonical = json.dumps(report_events, sort_keys=True, separators=(",", ":")).encode()
    report = {
        "schema": 1,
        "scope": "Pg16 writer replay only; upstream byte producer and complete table generation remain unresolved",
        "source": "probes/raw_11.txt",
        "writer": {
            "entry": "114:25",
            "input": "vararg[1]",
            "index_update": "up1 = up1 + 1",
            "write": "up2[up1] = input % 256",
            "computed_dispatch_register": "r6",
            "return": "52:28",
        },
        "event_count": len(report_events),
        "run_count": len(report_runs),
        "runs": report_runs,
        "events": report_events,
        "events_sha256": hashlib.sha256(canonical).hexdigest(),
        "all_events_match": True,
        "all_outputs_match_recovered_runs": True,
        "unresolved": [
            "the caller that supplies each vararg[1] byte",
            "how each run's initial up1 and destination up2 are established",
            "the complete 265-byte construction and encoder randomness",
        ],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

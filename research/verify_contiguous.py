#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from verify_nonwrite import Verification, crypt_block, load_buffers, put_varint, reduced_solutions


ARTIFACTS = Path(__file__).resolve().parent / "artifacts"


def main() -> int:
    v = Verification()
    report = json.loads((ARTIFACTS / "contiguous_archive_chains.json").read_text())
    initial = json.loads((ARTIFACTS / "nonwrite_recovery.json").read_text())
    archive_map = json.loads((ARTIFACTS / "archive_record_map.json").read_text())
    source = (ARTIFACTS / "large_buffer_copy_source.bin").read_bytes()
    reference = (ARTIFACTS / "reference_recovered.lua").read_bytes()
    buffers = load_buffers()

    v.equal("contiguous source hash", report["source_sha256"], hashlib.sha256(source).hexdigest())
    v.equal("contiguous chain count", report["chain_count"], 220)
    v.equal("contiguous entry count", report["entry_count"], 593)
    v.equal("contiguous unique plaintexts", report["unique_plaintext_count"], 593)
    v.equal("contiguous reference entries", report["reference_corroborated_entry_count"], 593)
    v.equal("contiguous ambiguous candidates", report["ambiguous_candidate_count"], 2)
    v.equal("contiguous overlap count", report["overlap_count"], 0)
    v.equal("contiguous covered bytes", report["known_and_contiguous_covered_bytes"], 194862)
    v.equal("contiguous remaining bytes", report["known_and_contiguous_remaining_bytes"], 25735)
    v.equal("contiguous initial overlap", report["initial_report_overlap_count"], 30)
    v.equal("contiguous combined unique", report["combined_unique_entry_count"], 613)
    v.equal("contiguous combined recovered", report["combined_recovered_entry_count"], 610)
    v.equal("contiguous combined unresolved", report["combined_unresolved_entry_count"], 3)
    v.equal(
        "contiguous chain lengths",
        report["chain_length_counts"],
        {"2": 125, "3": 54, "4": 30, "5": 9, "7": 1, "9": 1},
    )
    v.check("contiguous scope", "not a complete archive decoder" in report["scope"])

    intervals = [(record["header_offset"], record["data_end"]) for record in archive_map["records"]]
    all_entries = []
    all_hashes = set()
    for chain in report["chains"]:
        entries = chain["entries"]
        v.equal("contiguous chain start", chain["start"], entries[0]["header_offset"])
        v.equal("contiguous chain end", chain["end"], entries[-1]["data_end"])
        for previous, current in zip(entries, entries[1:]):
            v.equal("contiguous chain continuity", previous["data_end"], current["header_offset"])
        for entry in entries:
            all_entries.append(entry)
            intervals.append((entry["header_offset"], entry["data_end"]))
            v.equal("contiguous entry length", entry["data_end"] - entry["data_offset"], entry["length"])
            v.equal(
                "contiguous header encoding",
                source[entry["header_offset"] : entry["data_offset"]].hex(),
                entry["header_hex"],
            )
            v.equal("contiguous canonical varint", put_varint(entry["length"]).hex(), entry["header_hex"][2:])
            block = source[entry["data_offset"] : entry["data_end"]]
            v.equal("contiguous block hash", hashlib.sha256(block).hexdigest(), entry["source_block_sha256"])
            v.equal("contiguous recovered status", entry["search_status"], "recovered")
            v.equal("contiguous match count", len(entry["matches"]), 1)
            match = entry["matches"][0]
            plain = bytes.fromhex(match["plaintext_hex"])
            all_hashes.add(match["plain_sha256"])
            v.equal("contiguous plaintext hash", hashlib.sha256(plain).hexdigest(), match["plain_sha256"])
            v.equal("contiguous match source", match["match_source"], "reference_literal")
            v.check("contiguous reference plaintext", plain in reference)
            v.check("contiguous reference flag", match["reference_corroborated"])
            v.equal("contiguous reduced solutions", match["solutions"], reduced_solutions(block, plain))
            for solution in match["solutions"]:
                v.equal(
                    "contiguous equivalent transform",
                    crypt_block(block, solution["t"], solution["c0"], 0),
                    plain,
                )
            for buffer_id in match.get("buffer_ids", []):
                v.equal("contiguous buffer plaintext", buffers[buffer_id - 1], plain)
            printable = all(32 <= byte < 127 or byte in (9, 10, 13) for byte in plain)
            text = plain.decode("ascii") if printable else None
            v.equal("contiguous printable text", match["printable_text"], text)
    intervals.sort()
    for previous, current in zip(intervals, intervals[1:]):
        v.check("contiguous global overlap", current[0] >= previous[1])
    covered = 0
    end = 0
    for start, finish in intervals:
        if finish <= end:
            continue
        covered += finish - max(start, end)
        end = max(end, finish)
    v.equal("contiguous computed coverage", covered, report["known_and_contiguous_covered_bytes"])
    v.equal("contiguous computed remaining", len(source) - covered, report["known_and_contiguous_remaining_bytes"])
    v.equal("contiguous unique hashes", len(all_hashes), 593)

    initial_offsets = {entry["header_offset"] for entry in initial["entries"]}
    chain_offsets = {entry["header_offset"] for entry in all_entries}
    new_offsets = chain_offsets - initial_offsets
    v.equal("contiguous initial duplicates", len(initial_offsets & chain_offsets), 30)
    v.equal("contiguous combined unique computed", len(initial_offsets | chain_offsets), 613)
    v.equal(
        "contiguous combined recovered computed",
        initial["recovered_entry_count"] + len(new_offsets),
        610,
    )
    longest = max(report["chains"], key=lambda chain: len(chain["entries"]))
    v.equal("contiguous longest start", longest["start"], 202213)
    v.equal("contiguous longest end", longest["end"], 202302)
    v.equal("contiguous longest entries", len(longest["entries"]), 9)

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures[:20]:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} contiguous-chain checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

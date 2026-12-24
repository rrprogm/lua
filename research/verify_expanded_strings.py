#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from verify_nonwrite import (
    Verification,
    crypt_block,
    load_buffers,
    put_varint,
    reduced_solutions,
)


ARTIFACTS = Path(__file__).resolve().parent / "artifacts"


def main() -> int:
    v = Verification()
    report = json.loads((ARTIFACTS / "expanded_string_recovery.json").read_text())
    archive_map = json.loads((ARTIFACTS / "archive_record_map.json").read_text())
    contiguous_map = json.loads((ARTIFACTS / "contiguous_archive_chains.json").read_text())
    nonwrite_map = json.loads((ARTIFACTS / "nonwrite_recovery.json").read_text())
    source = (ARTIFACTS / "large_buffer_copy_source.bin").read_bytes()
    reference = (ARTIFACTS / "reference_recovered.lua").read_bytes()
    buffers = load_buffers()
    binary_reference = (ARTIFACTS / "recovered_2087.bin").read_bytes()

    v.equal("expanded source hash", report["source_sha256"], hashlib.sha256(source).hexdigest())
    v.equal("expanded candidate count", report["candidate_count"], 458)
    v.equal("expanded accepted strings", report["accepted_string_count"], 345)
    v.equal("expanded accepted string bytes", report["accepted_string_bytes"], 3592)
    v.equal("expanded ambiguous candidates", report["ambiguous_candidate_count"], 6)
    v.equal("expanded unmatched candidates", report["unmatched_candidate_count"], 106)
    v.equal("expanded binary records", report["binary_record_count"], 1)
    v.equal("expanded existing entries", report["existing_unique_entry_count"], 1005)
    v.equal("expanded combined entries", report["combined_unique_entry_count"], 1351)
    v.equal("expanded covered bytes", report["covered_bytes_including_existing"], 201498)
    v.equal("expanded remaining bytes", report["remaining_unclassified_bytes"], 19099)
    v.check("expanded scope", "not original encoder K/y" in report["scope"])

    existing = {}
    for source_name, records in (
        ("known", archive_map["records"]),
        (
            "contiguous",
            [entry for chain in contiguous_map["chains"] for entry in chain["entries"]],
        ),
        ("nonwrite", nonwrite_map["entries"]),
    ):
        for record in records:
            offset = record["header_offset"]
            value = (record["data_end"], record["length"], record["header_hex"])
            if offset in existing:
                v.equal("expanded existing duplicate", existing[offset], value)
            else:
                existing[offset] = value
    v.equal("expanded existing unique computed", len(existing), 1005)

    intervals = [(offset, value[0]) for offset, value in existing.items()]
    hashes = set()
    accepted_offsets = set()
    for entry in report["entries"]:
        offset = entry["header_offset"]
        accepted_offsets.add(offset)
        v.check("expanded new offset", offset not in existing)
        v.equal("expanded entry length", entry["data_end"] - entry["data_offset"], entry["length"])
        v.equal(
            "expanded header encoding",
            source[offset : entry["data_offset"]].hex(),
            entry["header_hex"],
        )
        v.equal("expanded canonical varint", put_varint(entry["length"]).hex(), entry["header_hex"][2:])
        block = source[entry["data_offset"] : entry["data_end"]]
        v.equal("expanded block hash", hashlib.sha256(block).hexdigest(), entry["source_block_sha256"])
        v.equal("expanded recovered status", entry["search_status"], "recovered")
        v.equal("expanded match count", len(entry["matches"]), 1)
        match = entry["matches"][0]
        plain = bytes.fromhex(match["plaintext_hex"])
        hashes.add(match["plain_sha256"])
        v.equal("expanded plaintext hash", hashlib.sha256(plain).hexdigest(), match["plain_sha256"])
        v.equal("expanded plaintext length", len(plain), entry["length"])
        printable = all(32 <= byte < 127 or byte in (9, 10, 13) for byte in plain)
        v.check("expanded printable", printable)
        v.equal("expanded printable text", match["printable_text"], plain.decode("ascii") if printable else None)
        v.equal("expanded reference flag", match["reference_corroborated"], plain in reference)
        v.equal("expanded buffer flag", match["buffer_corroborated"], bool(match["buffer_ids"]))
        v.check("expanded corroboration", plain in reference or bool(match["buffer_ids"]))
        for buffer_id in match["buffer_ids"]:
            v.equal("expanded buffer plaintext", buffers[buffer_id - 1], plain)
        expected_solutions = reduced_solutions(block, plain)
        v.equal("expanded reduced solutions", match["solutions"], expected_solutions)
        for solution in match["solutions"]:
            v.equal(
                "expanded equivalent transform",
                crypt_block(block, solution["t"], solution["c0"], 0),
                plain,
            )
        intervals.append((offset, entry["data_end"]))
    v.equal("expanded unique plaintexts", len(hashes), 345)
    v.equal("expanded accepted offsets", len(accepted_offsets), 345)
    v.check("expanded first string", report["entries"][0]["matches"][0]["printable_text"] == "Rare")
    v.check("expanded last string", report["entries"][-1]["matches"][0]["printable_text"] == "Stage13")

    binary_offsets = set()
    for record in report["binary_records"]:
        offset = record["header_offset"]
        binary_offsets.add(offset)
        v.check("expanded binary new offset", offset not in existing and offset not in accepted_offsets)
        block = source[record["data_offset"] : record["data_end"]]
        v.equal("expanded binary length", len(block), len(binary_reference))
        v.equal("expanded binary plaintext hash", hashlib.sha256(binary_reference).hexdigest(), record["plaintext_sha256"])
        v.equal("expanded binary block hash", hashlib.sha256(block).hexdigest(), record["source_block_sha256"])
        expected = reduced_solutions(block, binary_reference)
        v.equal(
            "expanded binary solutions",
            record["solutions"],
            [{"c0": solution["c0"], "t": solution["t"]} for solution in expected],
        )
        for solution in record["solutions"]:
            v.equal(
                "expanded binary transform",
                crypt_block(block, solution["t"], solution["c0"], 0),
                binary_reference,
            )
        intervals.append((offset, record["data_end"]))
    v.equal("expanded binary offset", binary_offsets, {173438})

    intervals.sort()
    for previous, current in zip(intervals, intervals[1:]):
        v.check("expanded global non-overlap", current[0] >= previous[1])
    covered = 0
    end = 0
    for start, finish in intervals:
        if finish <= end:
            continue
        covered += finish - max(start, end)
        end = max(end, finish)
    v.equal("expanded computed coverage", covered, report["covered_bytes_including_existing"])
    v.equal("expanded computed remaining", len(source) - covered, report["remaining_unclassified_bytes"])
    remaining = []
    position = 0
    for start, finish in intervals:
        if position < start:
            remaining.append({"start": position, "end": start, "length": start - position})
        position = max(position, finish)
    if position < len(source):
        remaining.append({"start": position, "end": len(source), "length": len(source) - position})
    v.equal("expanded remaining ranges", remaining, report["remaining_unclassified_ranges"])

    ambiguous_offsets = {item["candidate"]["header_offset"] for item in report["ambiguous_candidates"]}
    v.check("expanded ambiguity exclusion", not (ambiguous_offsets & accepted_offsets))
    v.check("expanded binary ambiguity exclusion", not (ambiguous_offsets & binary_offsets))

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures[:20]:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} expanded-string checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

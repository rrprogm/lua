#!/usr/bin/env python3
"""Reproduce the compact archive run map and marker-record permutation report."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"
SOURCE_NAME = "large_buffer_copy_source.bin"
SUMMARY_NAME = "block_recovery_summary.json"
MARKER = bytes.fromhex("810a29")
FIELD_VALUES = list(range(17, 33))
RESOLVED_RUN = {
    "start": 189,
    "length": 86,
    "headers": [{"header_offset": 187, "header_hex": "b856"}],
    "candidates": [
        {
            "K": [140],
            "y": 57,
            "c0": 21,
            "plain_sha": "a1738ac4f3aa39e4391445b73ad56b8e0e8f4da5523d279fe84bd703c26b2b8f",
        }
    ],
}
LARGE_HEADER = {"header_offset": 44562, "header_hex": "3f83ba68"}


def recurrence(length: int, initial: int) -> bytes:
    state = initial
    output = bytearray()
    for _ in range(length):
        state = (15 + 133 * state) & 255
        output.append(state)
    return bytes(output)


def transform(source: bytes, row: dict, candidate: dict) -> bytes:
    if len(candidate.get("K", [])) != 1:
        raise ValueError("block transform requires one XOR constant")
    start = row["start"]
    length = row["length"]
    key = candidate["K"][0]
    generated = recurrence(length, candidate["c0"])
    return bytes(
        value ^ key ^ state ^ candidate["y"]
        for value, state in zip(source[start : start + length], generated)
    )


def matching_candidates(source: bytes, row: dict) -> list[tuple[dict, bytes]]:
    matches = []
    for candidate in row["candidates"]:
        if len(candidate.get("K", [])) != 1:
            continue
        plain = transform(source, row, candidate)
        if hashlib.sha256(plain).hexdigest() == candidate["plain_sha"]:
            matches.append((candidate, plain))
    matches.sort(
        key=lambda item: (
            item[0].get("buffer_id", 0),
            item[0]["K"],
            item[0]["y"],
            item[0]["c0"],
            item[0]["plain_sha"],
        )
    )
    return matches


def header_for(row: dict) -> dict:
    headers = row.get("headers") or []
    if headers:
        return headers[0]
    if row["start"] == LARGE_HEADER["header_offset"] + 4:
        return LARGE_HEADER
    raise ValueError(f"no preserved header for run at {row['start']}")


def first_occurrence_permutation(plain: bytes) -> list[int]:
    seen = set()
    permutation = []
    for value in plain:
        if value in FIELD_VALUES and value not in seen:
            seen.add(value)
            permutation.append(value)
    return permutation


def main() -> None:
    source = (ARTIFACTS / SOURCE_NAME).read_bytes()
    rows = json.loads((ARTIFACTS / SUMMARY_NAME).read_text())
    rows.append(RESOLVED_RUN)
    records = []
    ambiguous = []
    failures = []
    for row in rows:
        matches = matching_candidates(source, row)
        if not matches:
            failures.append({"start": row["start"], "length": row["length"]})
            continue
        plain_hashes = sorted({hashlib.sha256(plain).hexdigest() for _, plain in matches})
        header = header_for(row)
        record = {
            "header_offset": header["header_offset"],
            "data_offset": row["start"],
            "data_end": row["start"] + row["length"],
            "header_hex": header["header_hex"],
            "header_tag": header["header_hex"][:2],
            "length": row["length"],
            "candidate_count": len(matches),
            "plaintext_sha256": plain_hashes[0] if len(plain_hashes) == 1 else None,
            "contains_0x84": None,
            "pre_marker_u32_groups": None,
            "pre_marker_aligned": None,
        }
        if len(plain_hashes) != 1:
            record["plaintext_candidates_sha256"] = plain_hashes
            ambiguous.append(
                {
                    "data_offset": row["start"],
                    "length": row["length"],
                    "candidate_plaintext_count": len(plain_hashes),
                }
            )
        else:
            record["parameters"] = {
                "K": matches[0][0]["K"][0],
                "y": matches[0][0]["y"],
                "c0": matches[0][0]["c0"],
            }
            plain = matches[0][1]
            marker_position = plain.find(b"\x84")
            record["contains_0x84"] = marker_position >= 0
            if marker_position >= 0:
                record["pre_marker_u32_groups"] = (marker_position - 11) // 4
                record["pre_marker_aligned"] = marker_position >= 11 and (marker_position - 11) % 4 == 0
            if len(plain) >= 11 and plain[8:11] == MARKER:
                permutation = first_occurrence_permutation(plain)
                rank = {value: index for index, value in enumerate(permutation)}
                normalized = bytes(rank.get(value, value) for value in plain)
                record["binary_marker"] = "810a29"
                record["prefix_hex"] = plain[:11].hex()
                record["normalized_prefix_hex"] = normalized[:11].hex()
                record["first_occurrence_permutation"] = permutation
                record["permutation_is_complete"] = sorted(permutation) == FIELD_VALUES
                record["first_occurrence_positions"] = {
                    str(value): plain.index(value) for value in permutation
                }
        records.append(record)
    if failures:
        raise ValueError(f"unvalidated runs: {failures}")
    records.sort(key=lambda record: record["header_offset"])
    gaps = []
    overlaps = []
    for previous, current in zip(records, records[1:]):
        if current["header_offset"] < previous["data_end"]:
            overlaps.append(
                {
                    "previous_data_end": previous["data_end"],
                    "next_header_offset": current["header_offset"],
                }
            )
        elif current["header_offset"] > previous["data_end"]:
            gaps.append(
                {
                    "start": previous["data_end"],
                    "end": current["header_offset"],
                    "length": current["header_offset"] - previous["data_end"],
                }
            )
    payload_covered = sum(record["length"] for record in records)
    header_bytes = sum(record["data_offset"] - record["header_offset"] for record in records)
    gap_bytes = sum(gap["length"] for gap in gaps)
    trailing_start = records[-1]["data_end"]
    trailing_bytes = len(source) - trailing_start
    marker_records = [record for record in records if "first_occurrence_permutation" in record]
    permutations = [tuple(record["first_occurrence_permutation"]) for record in marker_records]
    tag_counts = {}
    for record in records:
        tag = record["header_tag"]
        tag_counts[tag] = tag_counts.get(tag, 0) + 1
    aligned_by_tag = {}
    without_marker_by_tag = {}
    for record in records:
        tag = record["header_tag"]
        if record["pre_marker_aligned"]:
            aligned_by_tag[tag] = aligned_by_tag.get(tag, 0) + 1
        if record["contains_0x84"] is False:
            without_marker_by_tag[tag] = without_marker_by_tag.get(tag, 0) + 1
    ur_reference = (ARTIFACTS / "recovered_2087.bin").read_bytes()
    ur_marker_position = ur_reference.find(b"\x84")
    report = {
        "schema": 1,
        "scope": "Hash-validated candidate runs and structural marker evidence only; not a complete archive decoder, per-block parameter generator, prototype parser, or parity claim",
        "source": f"artifacts/{SOURCE_NAME}",
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "summary": f"artifacts/{SUMMARY_NAME}",
        "resolved_run": {
            "data_offset": 189,
            "length": 86,
            "K": 140,
            "c0": 21,
            "y": 57,
            "plaintext_sha256": RESOLVED_RUN["candidates"][0]["plain_sha"],
        },
        "run_count": len(records),
        "ambiguous_run_count": len(ambiguous),
        "ambiguous_runs": ambiguous,
        "payload_covered_bytes": payload_covered,
        "uncovered_bytes": len(source) - payload_covered,
        "record_header_bytes": header_bytes,
        "gaps_between_validated_runs": len(gaps),
        "gap_bytes": gap_bytes,
        "trailing_bytes": trailing_bytes,
        "overlap_count": len(overlaps),
        "overlaps": overlaps,
        "gaps": gaps,
        "marker_record_count": len(marker_records),
        "unique_permutation_count": len(set(permutations)),
        "all_marker_permutations_complete": all(sorted(item) == FIELD_VALUES for item in permutations),
        "header_tag_counts": tag_counts,
        "aligned_pre_marker_records_by_tag": aligned_by_tag,
        "unambiguous_records_without_0x84_by_tag": without_marker_by_tag,
        "normalized_prefix_scope": "Diagnostic rank-by-first-occurrence normalization only; not proof of a substitution cipher or field order",
        "reference_ur_record": {
            "length": len(ur_reference),
            "header_hex": ur_reference[:11].hex(),
            "first_0x84_offset": ur_marker_position,
            "pre_marker_u32_groups": (ur_marker_position - 11) // 4,
            "pre_marker_aligned": ur_marker_position >= 11 and (ur_marker_position - 11) % 4 == 0,
        },
        "permutation_scope": "First occurrence of each byte in 17..32 scanning the complete decrypted record from offset 0; this is a structural invariant, not proven field order",
        "records": records,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Verify exact preserved buffers and the marker-record container invariant.

This is an offline structural report.  It does not decode the record body,
identify prototype fields, recover encoder parameters, or establish parity.
"""

from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"
MARKER = bytes.fromhex("810a29")
FIELD_VALUES = set(range(17, 33))
NORMALIZED_HEADER = bytes.fromhex("0001020304050607810a29")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def source_hash(path: Path) -> dict:
    return {"path": str(path.relative_to(RESEARCH)), "sha256": sha256(path.read_bytes())}


def load_buffers() -> list[bytes]:
    packed = (ARTIFACTS / "all_buffers.bin").read_bytes()
    index = json.loads((ARTIFACTS / "all_buffers_index.json").read_text())
    buffers = []
    for entry in index:
        offset = entry["offset"]
        length = entry["length"]
        if struct.unpack_from("<I", packed, offset)[0] != length:
            raise ValueError(f"invalid packed buffer length at ID {entry['id']}")
        content = packed[offset + 4 : offset + 4 + length]
        if len(content) != length or sha256(content) != entry["sha256"]:
            raise ValueError(f"buffer hash mismatch at ID {entry['id']}")
        buffers.append(content)
    return buffers


def tail_candidates(buffer: bytes, start: int) -> list[int]:
    return [
        position
        for position in range(start, len(buffer) - 8)
        if buffer[position] == 0x84
        and all(17 <= buffer[position + 3 + j] <= 32 for j in range(6))
    ]


def normalize(buffer: bytes, tail: int) -> tuple[dict[int, int], bytes]:
    # This mapping is deliberately constructed from the observed header and
    # tail positions.  It is a diagnostic normalization, not a recovered key.
    values = list(buffer[1:8]) + list(buffer[tail + 3 : tail + 9])
    remaining = []
    for value in buffer[tail + 9 :]:
        if 17 <= value <= 32 and value not in values and value not in remaining:
            remaining.append(value)
    values += remaining[:3]
    if len(values) != 16 or set(values) != FIELD_VALUES:
        raise ValueError("marker record does not contain the expected 16 symbols")
    mapping = {value: index + 1 for index, value in enumerate(values)}
    return mapping, bytes(mapping.get(value, value) for value in buffer)


def main() -> None:
    buffers = load_buffers()
    archive = json.loads((ARTIFACTS / "archive_record_map.json").read_text())
    by_hash: dict[str, list[int]] = {}
    for buffer_id, buffer in enumerate(buffers, 1):
        by_hash.setdefault(sha256(buffer), []).append(buffer_id)

    archive_matches: dict[int, dict] = {}
    for record in archive["records"]:
        if record.get("binary_marker") != "810a29":
            continue
        ids = by_hash.get(record.get("plaintext_sha256", ""), [])
        if len(ids) != 1:
            raise ValueError(f"archive plaintext does not have one exact buffer at {record['header_offset']}")
        archive_matches[ids[0]] = {
            "header_offset": record["header_offset"],
            "data_offset": record["data_offset"],
            "plaintext_sha256": record["plaintext_sha256"],
        }
    if len(archive_matches) != 281:
        raise ValueError(f"unexpected archive marker match count: {len(archive_matches)}")

    reference = (ARTIFACTS / "recovered_2087.bin").read_bytes()
    reference_ids = by_hash.get(sha256(reference), [])
    if reference_ids != [622] or buffers[621] != reference:
        raise ValueError("independent 2,087-byte reference buffer mismatch")

    records = []
    for buffer_id, buffer in enumerate(buffers, 1):
        if len(buffer) < 15 or buffer[8:11] != MARKER:
            continue
        if buffer[0] != 0 or len(set(buffer[1:8])) != 7 or not set(buffer[1:8]) <= FIELD_VALUES:
            raise ValueError(f"invalid marker header at buffer {buffer_id}")
        count = struct.unpack_from("<I", buffer, 11)[0]
        word_region_end = 15 + 4 * count
        if word_region_end > len(buffer):
            raise ValueError(f"word region out of bounds at buffer {buffer_id}")
        candidates = tail_candidates(buffer, word_region_end)
        if len(candidates) != 1:
            raise ValueError(f"non-unique tail at buffer {buffer_id}: {candidates}")
        tail = candidates[0]
        mapping, normalized = normalize(buffer, tail)
        if normalized[:11] != NORMALIZED_HEADER:
            raise ValueError(f"normalized header mismatch at buffer {buffer_id}")
        if normalized[tail] != 0x84 or list(normalized[tail + 3 : tail + 9]) != list(range(8, 14)):
            raise ValueError(f"normalized tail mismatch at buffer {buffer_id}")
        match = archive_matches.get(buffer_id)
        records.append(
            {
                "buffer_id": buffer_id,
                "length": len(buffer),
                "sha256": sha256(buffer),
                "archive_match": match,
                "count": count,
                "word_region_end": word_region_end,
                "tail_offset": tail,
                "intermediate_bytes": tail - word_region_end,
                "header_symbols": list(buffer[1:8]),
                "tail_symbols": list(buffer[tail + 3 : tail + 9]),
                "normalization_mapping": {str(key): value for key, value in sorted(mapping.items())},
                "normalized_header_hex": normalized[:11].hex(),
                "normalized_tail_hex": normalized[tail : tail + 9].hex(),
                "normalized_tail_signature": "84????08090a0b0c0d",
            }
        )

    if len(records) != 282:
        raise ValueError(f"unexpected marker buffer count: {len(records)}")
    if sum(record["archive_match"] is not None for record in records) != 281:
        raise ValueError("archive match coverage mismatch")
    if any(record["intermediate_bytes"] % 4 for record in records):
        raise ValueError("intermediate region is not four-byte aligned")
    if len({record["sha256"] for record in records}) != 282:
        raise ValueError("duplicate marker buffers")

    report = {
        "schema": 1,
        "scope": "Exact preserved-buffer matches and a diagnostic marker-container invariant only; record-body semantics, prototype fields, original encoder parameters, and parity are not recovered",
        "sources": [
            source_hash(ARTIFACTS / "all_buffers.bin"),
            source_hash(ARTIFACTS / "all_buffers_index.json"),
            source_hash(ARTIFACTS / "archive_record_map.json"),
            source_hash(ARTIFACTS / "recovered_2087.bin"),
        ],
        "container_model": {
            "marker_offset": 8,
            "marker_hex": MARKER.hex(),
            "header_length": 11,
            "count_offset": 11,
            "count_encoding": "uint32_le",
            "word_region": "15 + 4*count bytes from buffer start",
            "tail_rule": "after the word region, exactly one 0x84 byte with six symbol bytes at tail+3..tail+8",
            "intermediate_alignment": "tail_offset - word_region_end is divisible by four for every record",
            "normalization_scope": "Mapping observed header/tail symbols to canonical ranks is constructed from the positions being tested; it is not independent proof of a substitution cipher or field semantics",
        },
        "summary": {
            "marker_buffer_count": len(records),
            "archive_mapped_exact_match_count": 281,
            "independent_reference_match_count": 1,
            "independent_reference_buffer_id": 622,
            "independent_reference_sha256": sha256(reference),
            "unique_tail_candidate_count": 282,
            "normalized_header_match_count": 282,
            "normalized_tail_signature_match_count": 282,
            "four_byte_aligned_intermediate_count": 282,
            "unique_marker_buffer_hash_count": 282,
        },
        "records": records,
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

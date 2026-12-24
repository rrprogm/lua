#!/usr/bin/env python3
"""Recover additional unambiguous archive string entries from preserved evidence."""

from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from recover_nonwrite_entries import (
    ARTIFACTS,
    crypt_block,
    header_candidates,
    load_buffers,
    reference_candidates,
)


TAG_STRING = "b8"
TAG_BINARY = "3f"


def recurrence(length: int, initial: int) -> bytes:
    state = initial
    output = bytearray()
    for _ in range(length):
        state = (15 + 133 * state) & 255
        output.append(state)
    return bytes(output)


def make_c0_index() -> dict[int, list[int]]:
    result = defaultdict(list)
    for c0 in range(256):
        generated = recurrence(2, c0)
        result[generated[0] ^ generated[1]].append(c0)
    return result


def reduced_solutions(
    block: bytes,
    plain: bytes,
    c0_by_xor: dict[int, list[int]],
) -> list[tuple[int, int]]:
    if len(block) != len(plain) or len(block) < 3:
        return []
    difference = bytes(a ^ b for a, b in zip(block, plain))
    solutions = []
    for c0 in c0_by_xor[difference[0] ^ difference[1]]:
        generated = recurrence(len(block), c0)
        t = difference[0] ^ generated[0]
        if all(
            difference[index] == (t ^ generated[index])
            for index in range(2, len(block))
        ):
            solutions.append((c0, t))
    return solutions


def existing_entries(
    archive_map: dict,
    contiguous_map: dict,
    nonwrite_map: dict,
) -> dict[int, dict]:
    entries = {}
    sources = [
        ("known", archive_map["records"]),
        (
            "contiguous",
            [entry for chain in contiguous_map["chains"] for entry in chain["entries"]],
        ),
        ("nonwrite", nonwrite_map["entries"]),
    ]
    for source, records in sources:
        for record in records:
            offset = record["header_offset"]
            value = {
                "data_end": record["data_end"],
                "length": record["length"],
                "header_hex": record["header_hex"],
                "source": source,
            }
            if offset in entries:
                previous = entries[offset]
                if any(previous[key] != value[key] for key in ("data_end", "length", "header_hex")):
                    raise ValueError(f"conflicting existing archive entries at {offset}")
            else:
                entries[offset] = value
    return entries


def uncovered_ranges(source_length: int, entries: dict[int, dict]) -> list[tuple[int, int]]:
    intervals = sorted((offset, entry["data_end"]) for offset, entry in entries.items())
    covered = []
    for start, end in intervals:
        if covered and start <= covered[-1][1]:
            covered[-1][1] = max(covered[-1][1], end)
        else:
            covered.append([start, end])
    result = []
    position = 0
    for start, end in covered:
        if position < start:
            result.append((position, start))
        position = max(position, end)
    if position < source_length:
        result.append((position, source_length))
    return result


def printable(plain: bytes) -> bool:
    return all(32 <= byte < 127 or byte in (9, 10, 13) for byte in plain)


def match_record(
    plain: bytes,
    solutions: set[tuple[int, int]],
    reference: bytes,
    buffer_ids: list[int],
) -> dict:
    text = plain.decode("ascii") if printable(plain) else None
    return {
        "plain_sha256": hashlib.sha256(plain).hexdigest(),
        "plaintext_hex": plain.hex(),
        "printable_text": text,
        "solutions": [{"c0": c0, "t": t} for c0, t in sorted(solutions)],
        "buffer_ids": buffer_ids,
        "reference_corroborated": plain in reference,
        "buffer_corroborated": bool(buffer_ids),
        "parameter_scope": "reduced (c0, t=K XOR y); not original K/y recovery",
    }


def main() -> None:
    source = (ARTIFACTS / "large_buffer_copy_source.bin").read_bytes()
    reference = (ARTIFACTS / "reference_recovered.lua").read_bytes()
    binary_reference = (ARTIFACTS / "recovered_2087.bin").read_bytes()
    archive_map = json.loads((ARTIFACTS / "archive_record_map.json").read_text())
    contiguous_map = json.loads((ARTIFACTS / "contiguous_archive_chains.json").read_text())
    nonwrite_map = json.loads((ARTIFACTS / "nonwrite_recovery.json").read_text())
    entries = existing_entries(archive_map, contiguous_map, nonwrite_map)
    gaps = uncovered_ranges(len(source), entries)

    buffers = load_buffers()
    buffer_ids_by_plain = defaultdict(list)
    for number, plain in enumerate(buffers, 1):
        buffer_ids_by_plain[plain].append(number)
    unique_buffers = set(buffer_ids_by_plain)
    reference_by_length = reference_candidates(reference)
    candidates_by_length = defaultdict(set)
    for length, plains in reference_by_length.items():
        candidates_by_length[length].update(plains)
    for plain in unique_buffers:
        candidates_by_length[len(plain)].add(plain)

    c0_by_xor = make_c0_index()
    candidates = []
    for candidate in header_candidates(source):
        offset = candidate["header_offset"]
        if offset in entries:
            continue
        if not any(
            offset >= start and candidate["data_end"] <= end
            for start, end in gaps
        ):
            continue
        candidates.append(candidate)

    accepted = []
    ambiguous = []
    unmatched = []
    for candidate in candidates:
        block = source[candidate["data_offset"] : candidate["data_end"]]
        groups = {}
        for plain in candidates_by_length.get(candidate["length"], set()):
            solutions = reduced_solutions(block, plain, c0_by_xor)
            if not solutions:
                continue
            for c0, t in solutions:
                if crypt_block(block, t, c0, 0) != plain:
                    raise ValueError("reduced transform replay failed")
            digest = hashlib.sha256(plain).hexdigest()
            group = groups.setdefault(
                digest,
                {"plain": plain, "solutions": set()},
            )
            group["solutions"].update(solutions)
        if not groups:
            unmatched.append(candidate)
            continue
        if len(groups) != 1:
            ambiguous.append(
                {
                    "candidate": candidate,
                    "plaintext_candidates": [
                        {
                            "plaintext_hex": group["plain"].hex(),
                            "plain_sha256": digest,
                            "solution_count": len(group["solutions"]),
                        }
                        for digest, group in sorted(groups.items())
                    ],
                }
            )
            continue
        group = next(iter(groups.values()))
        plain = group["plain"]
        buffer_ids = buffer_ids_by_plain.get(plain, [])
        corroborated = plain in reference or bool(buffer_ids)
        if candidate["tag"] == TAG_BINARY and plain == binary_reference:
            continue
        if (
            candidate["tag"] == TAG_STRING
            and candidate["length"] >= 3
            and printable(plain)
            and corroborated
        ):
            accepted.append(
                {
                    "header_offset": candidate["header_offset"],
                    "header_hex": candidate["header_hex"],
                    "header_tag": candidate["tag"],
                    "data_offset": candidate["data_offset"],
                    "data_end": candidate["data_end"],
                    "length": candidate["length"],
                    "source_block_sha256": hashlib.sha256(block).hexdigest(),
                    "search_status": "recovered",
                    "matches": [match_record(plain, group["solutions"], reference, buffer_ids)],
                }
            )
        else:
            ambiguous.append(
                {
                    "candidate": candidate,
                    "plaintext_candidates": [
                        {
                            "plaintext_hex": plain.hex(),
                            "plain_sha256": hashlib.sha256(plain).hexdigest(),
                            "solution_count": len(group["solutions"]),
                            "reference_corroborated": plain in reference,
                            "buffer_corroborated": bool(buffer_ids),
                        }
                    ],
                }
            )

    accepted.sort(key=lambda entry: entry["header_offset"])
    intervals = [(entry["header_offset"], entry["data_end"]) for entry in accepted]
    intervals.extend(
        (offset, entry["data_end"]) for offset, entry in entries.items()
    )
    intervals.sort()
    for previous, current in zip(intervals, intervals[1:]):
        if current[0] < previous[1]:
            raise ValueError(f"overlapping accepted archive intervals: {previous} {current}")
    if len({entry["matches"][0]["plain_sha256"] for entry in accepted}) != len(accepted):
        raise ValueError("duplicate accepted plaintext")

    binary_records = []
    for candidate in candidates:
        if candidate["tag"] != TAG_BINARY:
            continue
        block = source[candidate["data_offset"] : candidate["data_end"]]
        if len(block) != len(binary_reference):
            continue
        solutions = reduced_solutions(block, binary_reference, c0_by_xor)
        if not solutions:
            continue
        for c0, t in solutions:
            if crypt_block(block, t, c0, 0) != binary_reference:
                raise ValueError("binary reference transform replay failed")
        binary_records.append(
            {
                "header_offset": candidate["header_offset"],
                "header_hex": candidate["header_hex"],
                "header_tag": candidate["tag"],
                "data_offset": candidate["data_offset"],
                "data_end": candidate["data_end"],
                "length": candidate["length"],
                "source_block_sha256": hashlib.sha256(block).hexdigest(),
                "plaintext_sha256": hashlib.sha256(binary_reference).hexdigest(),
                "matches_preserved_recovered_2087": True,
                "solutions": [
                    {"c0": c0, "t": t} for c0, t in sorted(solutions)
                ],
            }
        )

    all_intervals = intervals + [
        (record["header_offset"], record["data_end"]) for record in binary_records
    ]
    all_intervals.sort()
    for previous, current in zip(all_intervals, all_intervals[1:]):
        if current[0] < previous[1]:
            raise ValueError(f"overlapping binary/string intervals: {previous} {current}")
    covered = 0
    end = 0
    for start, finish in all_intervals:
        if finish <= end:
            continue
        covered += finish - max(start, end)
        end = max(end, finish)
    remaining = []
    position = 0
    for start, finish in all_intervals:
        if position < start:
            remaining.append({"start": position, "end": start, "length": start - position})
        position = max(position, finish)
    if position < len(source):
        remaining.append({"start": position, "end": len(source), "length": len(source) - position})

    report = {
        "schema": 1,
        "scope": "Additional unambiguous printable string entries and one preserved binary record; reduced transform parameters are not original encoder K/y values",
        "source": "artifacts/large_buffer_copy_source.bin",
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "candidate_count": len(candidates),
        "accepted_string_count": len(accepted),
        "accepted_string_bytes": sum(entry["length"] for entry in accepted),
        "ambiguous_candidate_count": len(ambiguous),
        "unmatched_candidate_count": len(unmatched),
        "binary_record_count": len(binary_records),
        "existing_unique_entry_count": len(entries),
        "combined_unique_entry_count": len(entries) + len(accepted) + len(binary_records),
        "covered_bytes_including_existing": covered,
        "remaining_unclassified_bytes": len(source) - covered,
        "remaining_unclassified_ranges": remaining,
        "entries": accepted,
        "binary_records": binary_records,
        "ambiguous_candidates": ambiguous,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

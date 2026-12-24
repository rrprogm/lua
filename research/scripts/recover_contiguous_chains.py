#!/usr/bin/env python3
"""Extract unambiguous contiguous archive chains with reference-corroborated plaintext."""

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
    make_match,
    reference_candidates,
)


def fast_solutions(block: bytes, plain: bytes, c0_by_xor: dict[int, list[int]]) -> list[dict[str, int]]:
    if len(block) != len(plain) or len(block) < 2:
        return []
    difference = bytes(a ^ b for a, b in zip(block, plain))
    solutions = []
    for c0 in c0_by_xor[difference[0] ^ difference[1]]:
        state = c0
        generated = bytearray()
        for _ in range(len(block)):
            state = (15 + 133 * state) & 255
            generated.append(state)
        t = difference[0] ^ generated[0]
        if all(difference[i] == (t ^ generated[i]) for i in range(2, len(block))):
            solutions.append({"c0": c0, "t": t})
    return solutions


def main() -> None:
    source = (ARTIFACTS / "large_buffer_copy_source.bin").read_bytes()
    archive_map = json.loads((ARTIFACTS / "archive_record_map.json").read_text())
    initial = json.loads((ARTIFACTS / "nonwrite_recovery.json").read_text())
    reference = (ARTIFACTS / "reference_recovered.lua").read_bytes()
    buffers = load_buffers()
    reference_by_length = reference_candidates(reference)
    buffers_by_length = defaultdict(list)
    for number, buffer in enumerate(buffers, 1):
        buffers_by_length[len(buffer)].append((number, buffer))
    candidates = header_candidates(source)
    known_offsets = {record["header_offset"] for record in archive_map["records"]}
    gap_ranges = [(gap["start"], gap["end"]) for gap in archive_map["gaps"]]
    c0_by_xor = defaultdict(list)
    for c0 in range(256):
        e0 = (15 + 133 * c0) & 255
        e1 = (15 + 133 * e0) & 255
        c0_by_xor[e0 ^ e1].append(c0)

    validated = {}
    ambiguous_count = 0
    for candidate in candidates:
        offset = candidate["header_offset"]
        length = candidate["length"]
        if offset in known_offsets or length < 4:
            continue
        if not any(start <= offset < end for start, end in gap_ranges):
            continue
        block = source[candidate["data_offset"] : candidate["data_end"]]
        groups = {}
        for plain in reference_by_length.get(length, set()):
            if plain not in reference:
                continue
            solutions = fast_solutions(block, plain, c0_by_xor)
            if not solutions:
                continue
            for solution in solutions:
                if crypt_block(block, solution["t"], solution["c0"], 0) != plain:
                    raise ValueError("reference transform validation failed")
            digest = hashlib.sha256(plain).hexdigest()
            group = groups.setdefault(digest, {"plain": plain, "solutions": set(), "buffer_ids": set()})
            group["solutions"].update((solution["c0"], solution["t"]) for solution in solutions)
        for number, plain in buffers_by_length[length]:
            if plain not in reference:
                continue
            solutions = fast_solutions(block, plain, c0_by_xor)
            if not solutions:
                continue
            for solution in solutions:
                if crypt_block(block, solution["t"], solution["c0"], 0) != plain:
                    raise ValueError("buffer transform validation failed")
            digest = hashlib.sha256(plain).hexdigest()
            group = groups.setdefault(digest, {"plain": plain, "solutions": set(), "buffer_ids": set()})
            group["solutions"].update((solution["c0"], solution["t"]) for solution in solutions)
            group["buffer_ids"].add(number)
        if len(groups) == 1:
            validated[offset] = (candidate, next(iter(groups.values())))
        elif groups:
            ambiguous_count += 1

    by_start = defaultdict(list)
    incoming = defaultdict(list)
    for candidate, _ in validated.values():
        by_start[candidate["header_offset"]].append(candidate)
        incoming[candidate["data_end"]].append(candidate)
    chain_starts = [offset for offset in validated if not incoming[offset]]
    paths = []
    for start in chain_starts:
        path = []
        position = start
        while (
            position in by_start
            and len(by_start[position]) == 1
            and len(incoming[position]) <= 1
        ):
            candidate = by_start[position][0]
            path.append(candidate)
            position = candidate["data_end"]
        if len(path) >= 2:
            paths.append(path)
    paths.sort(key=lambda path: path[0]["header_offset"])

    intervals = []
    for record in archive_map["records"]:
        intervals.append((record["header_offset"], record["data_end"]))
    for path in paths:
        for candidate in path:
            intervals.append((candidate["header_offset"], candidate["data_end"]))
    intervals.sort()
    for previous, current in zip(intervals, intervals[1:]):
        if current[0] < previous[1]:
            raise ValueError(f"overlapping archive intervals: {previous} {current}")
    covered = 0
    end = 0
    for start, finish in intervals:
        if finish <= end:
            continue
        covered += finish - max(start, end)
        end = max(end, finish)

    chains = []
    for path in paths:
        chain_entries = []
        for candidate in path:
            _, group = validated[candidate["header_offset"]]
            block = source[candidate["data_offset"] : candidate["data_end"]]
            match = make_match(
                group["plain"],
                group["solutions"],
                "reference_literal",
                reference,
                sorted(group["buffer_ids"]),
            )
            match["reference_corroborated"] = group["plain"] in reference
            chain_entries.append(
                {
                    "header_offset": candidate["header_offset"],
                    "header_hex": candidate["header_hex"],
                    "header_tag": candidate["tag"],
                    "data_offset": candidate["data_offset"],
                    "data_end": candidate["data_end"],
                    "length": candidate["length"],
                    "source_block_sha256": hashlib.sha256(block).hexdigest(),
                    "search_status": "recovered",
                    "matches": [match],
                }
            )
        chains.append(
            {
                "start": path[0]["header_offset"],
                "end": path[-1]["data_end"],
                "entries": chain_entries,
            }
        )

    initial_offsets = {entry["header_offset"] for entry in initial["entries"]}
    chain_offsets = {entry["header_offset"] for chain in chains for entry in chain["entries"]}
    new_offsets = chain_offsets - initial_offsets
    initial_recovered = initial["recovered_entry_count"]
    report = {
        "schema": 1,
        "scope": "Unambiguous contiguous canonical header chains with one reference-corroborated plaintext per entry; not a complete archive decoder or original parameter recovery",
        "source": "artifacts/large_buffer_copy_source.bin",
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "chain_count": len(chains),
        "entry_count": sum(len(chain["entries"]) for chain in chains),
        "unique_plaintext_count": len(
            {match["plain_sha256"] for chain in chains for entry in chain["entries"] for match in entry["matches"]}
        ),
        "reference_corroborated_entry_count": sum(
            any(match["reference_corroborated"] for match in entry["matches"])
            for chain in chains
            for entry in chain["entries"]
        ),
        "ambiguous_candidate_count": ambiguous_count,
        "overlap_count": 0,
        "known_and_contiguous_covered_bytes": covered,
        "known_and_contiguous_remaining_bytes": len(source) - covered,
        "initial_report_overlap_count": len(initial_offsets & chain_offsets),
        "combined_unique_entry_count": len(initial_offsets | chain_offsets),
        "combined_recovered_entry_count": initial_recovered + len(new_offsets),
        "combined_unresolved_entry_count": initial["unresolved_entry_count"],
        "chain_length_counts": {
            str(length): sum(len(chain["entries"]) == length for chain in chains)
            for length in sorted({len(chain["entries"]) for chain in chains})
        },
        "chains": chains,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

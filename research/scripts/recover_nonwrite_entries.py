#!/usr/bin/env python3
"""Recover plaintext for uniquely covered non-write archive header chains."""

from __future__ import annotations

import hashlib
import json
import re
import struct
from collections import defaultdict
from functools import lru_cache
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"
GROUP_ORDERS = {1: (0,), 2: (0, 1), 3: (0, 2, 1), 4: (3, 1, 0, 2)}
TAGS = (0x3F, 0xB8)


def natural_groups(value: int) -> list[int]:
    groups = []
    while value >= 128:
        groups.append(value & 127)
        value >>= 7
    groups.append(value)
    return list(reversed(groups))


def put_varint(value: int) -> bytes:
    groups = natural_groups(value)
    order = GROUP_ORDERS[len(groups)]
    groups = [groups[index] for index in order]
    return bytes(
        group | (0x80 if index + 1 < len(groups) else 0)
        for index, group in enumerate(groups)
    )


def get_varint(data: bytes, offset: int) -> tuple[int, int]:
    groups = []
    while True:
        if offset >= len(data):
            raise ValueError("truncated varint")
        if len(groups) >= 4:
            raise ValueError("varint is too wide")
        byte = data[offset]
        offset += 1
        groups.append(byte & 127)
        if byte < 128:
            break
    order = GROUP_ORDERS[len(groups)]
    natural = [0] * len(groups)
    for transmitted_index, natural_index in enumerate(order):
        natural[natural_index] = groups[transmitted_index]
    value = 0
    for group in natural:
        value = (value << 7) | group
    return value, offset


def recurrence(length: int, initial: int) -> bytes:
    state = initial
    output = bytearray()
    for _ in range(length):
        state = (15 + 133 * state) & 255
        output.append(state)
    return bytes(output)


def crypt_block(data: bytes, key: int, c0: int, y: int) -> bytes:
    state = c0
    output = bytearray()
    for byte in data:
        state = (15 + 133 * state) & 255
        output.append(byte ^ key ^ state ^ y)
    return bytes(output)


def solve_reduced(block: bytes, plain: bytes) -> list[dict[str, int]]:
    if len(block) != len(plain) or not block:
        return []
    difference = bytes(a ^ b for a, b in zip(block, plain))
    solutions = []
    for c0 in range(256):
        generated = recurrence(len(block), c0)
        t = difference[0] ^ generated[0]
        if all(difference[i] == (t ^ generated[i]) for i in range(1, len(block))):
            solutions.append({"c0": c0, "t": t})
    return solutions


def reference_candidates(reference: bytes) -> dict[int, set[bytes]]:
    text = reference.decode("utf-8", errors="replace")
    candidates = set()
    for match in re.finditer(r'"((?:\\.|[^"\\])*)"|\'((?:\\.|[^\'\\])*)\'', text):
        raw = match.group(1) if match.group(1) is not None else match.group(2)
        candidates.add(raw.encode("utf-8", errors="replace"))
        candidates.add(raw.encode("latin1", errors="replace"))
    for match in re.finditer(r"[A-Za-z_][A-Za-z0-9_]*", text):
        candidates.add(match.group(0).encode("ascii"))
    for match in re.finditer(rb"[ -~]{4,}", reference):
        candidates.add(match.group(0))
    by_length = defaultdict(set)
    for candidate in candidates:
        by_length[len(candidate)].add(candidate)
    return by_length


def solve_binary_invariant(block: bytes) -> list[dict]:
    if len(block) < 11:
        return []
    marker = bytes.fromhex("810a29")
    solutions = []
    for c0 in range(256):
        generated = recurrence(len(block), c0)
        t = block[0] ^ generated[0]
        plain = bytes(value ^ t ^ state for value, state in zip(block, generated))
        if plain[0] != 0 or plain[8:11] != marker:
            continue
        if len(set(plain[1:8])) != 7 or not all(17 <= value <= 32 for value in plain[1:8]):
            continue
        marker_position = plain.find(b"\x84")
        if marker_position < 11 or (marker_position - 11) % 4:
            continue
        seen = set()
        permutation = []
        for value in plain:
            if 17 <= value <= 32 and value not in seen:
                seen.add(value)
                permutation.append(value)
        if sorted(permutation) != list(range(17, 33)):
            continue
        for solution in ({"c0": c0, "t": t},):
            if crypt_block(block, solution["t"], solution["c0"], 0) != plain:
                raise ValueError("binary invariant transform validation failed")
        solutions.append(
            {
                "plain": plain,
                "solutions": [{"c0": c0, "t": t}],
                "first_0x84_offset": marker_position,
                "pre_marker_u32_groups": (marker_position - 11) // 4,
                "first_occurrence_permutation": permutation,
            }
        )
    return solutions


def make_match(
    plain: bytes,
    solutions: set[tuple[int, int]],
    match_source: str,
    reference: bytes,
    buffer_ids: list[int] | None = None,
    extra: dict | None = None,
) -> dict:
    printable = all(32 <= byte < 127 or byte in (9, 10, 13) for byte in plain)
    try:
        text = plain.decode("ascii") if printable else None
    except UnicodeDecodeError:
        text = None
    record = {
        "plain_sha256": hashlib.sha256(plain).hexdigest(),
        "plaintext_hex": plain.hex(),
        "match_source": match_source,
        "solutions": [{"c0": c0, "t": t} for c0, t in sorted(solutions)],
        "printable_text": text,
        "reference_corroborated": bool(text is not None and text.encode("ascii") in reference),
    }
    if buffer_ids is not None:
        record["buffer_ids"] = sorted(buffer_ids)
    if extra:
        record.update(extra)
    return record


def load_buffers() -> list[bytes]:
    packed = (ARTIFACTS / "all_buffers.bin").read_bytes()
    index = json.loads((ARTIFACTS / "all_buffers_index.json").read_text())
    buffers = []
    for entry in index:
        offset = entry["offset"]
        length = entry["length"]
        if struct.unpack_from("<I", packed, offset)[0] != length:
            raise ValueError("invalid packed buffer length")
        buffers.append(packed[offset + 4 : offset + 4 + length])
    return buffers


def header_candidates(source: bytes) -> list[dict]:
    candidates = []
    for position, tag in enumerate(source):
        if tag not in TAGS:
            continue
        for width in range(1, 5):
            end = position + 1 + width
            if end > len(source):
                continue
            raw = source[position + 1 : end]
            if any(not byte & 0x80 for byte in raw[:-1]) or raw[-1] & 0x80:
                continue
            try:
                value, parsed_end = get_varint(source, position + 1)
            except ValueError:
                continue
            if parsed_end != end or put_varint(value) != raw:
                continue
            data_end = end + value
            if data_end > len(source):
                continue
            candidates.append(
                {
                    "header_offset": position,
                    "tag": f"{tag:02x}",
                    "header_hex": source[position:end].hex(),
                    "length": value,
                    "data_offset": end,
                    "data_end": data_end,
                }
            )
    return candidates


def unique_chains(
    start: int,
    end: int,
    by_start: dict[int, list[dict]],
) -> list[list[dict]]:
    @lru_cache(None)
    def solve(position: int) -> list[list[dict]]:
        if position == end:
            return [[]]
        paths = []
        for candidate in by_start.get(position, []):
            if candidate["data_end"] > end:
                continue
            for tail in solve(candidate["data_end"]):
                paths.append([candidate] + tail)
                if len(paths) >= 2:
                    return paths
        return paths

    return solve(start)


def main() -> None:
    source = (ARTIFACTS / "large_buffer_copy_source.bin").read_bytes()
    archive_map = json.loads((ARTIFACTS / "archive_record_map.json").read_text())
    reference = (ARTIFACTS / "reference_recovered.lua").read_bytes()
    buffers = load_buffers()
    by_length = defaultdict(list)
    for number, buffer in enumerate(buffers, 1):
        by_length[len(buffer)].append((number, buffer))
    reference_by_length = reference_candidates(reference)
    candidates = header_candidates(source)
    by_start = defaultdict(list)
    for candidate in candidates:
        by_start[candidate["header_offset"]].append(candidate)

    chains = []
    entries = []
    for gap in archive_map["gaps"]:
        paths = unique_chains(gap["start"], gap["end"], by_start)
        if len(paths) != 1:
            continue
        path = paths[0]
        chains.append(
            {
                "start": gap["start"],
                "end": gap["end"],
                "entry_header_offsets": [candidate["header_offset"] for candidate in path],
            }
        )
        for candidate in path:
            start = candidate["data_offset"]
            length = candidate["length"]
            block = source[start : start + length]
            entry = {
                "gap_start": gap["start"],
                "gap_end": gap["end"],
                "header_offset": candidate["header_offset"],
                "header_hex": candidate["header_hex"],
                "header_tag": candidate["tag"],
                "data_offset": start,
                "data_end": candidate["data_end"],
                "length": length,
                "source_block_sha256": hashlib.sha256(block).hexdigest(),
                "search_status": "underdetermined_short_block" if length < 4 else "unresolved",
                "matches": [],
            }
            if length >= 4:
                grouped = {}
                for number, plain in by_length[length]:
                    solutions = solve_reduced(block, plain)
                    if not solutions:
                        continue
                    for solution in solutions:
                        if crypt_block(block, solution["t"], solution["c0"], 0) != plain:
                            raise ValueError("reduced transform validation failed")
                    digest = hashlib.sha256(plain).hexdigest()
                    if digest not in grouped:
                        grouped[digest] = {"buffer_ids": [], "solutions": set(), "plain": plain}
                    grouped[digest]["buffer_ids"].append(number)
                    grouped[digest]["solutions"].update(
                        (solution["c0"], solution["t"]) for solution in solutions
                    )
                for digest in sorted(grouped):
                    group = grouped[digest]
                    entry["matches"].append(
                        make_match(
                            group["plain"],
                            group["solutions"],
                            "preserved_buffer",
                            reference,
                            group["buffer_ids"],
                        )
                    )
                if not entry["matches"] and entry["header_tag"] == "3f":
                    binary_groups = {}
                    for result in solve_binary_invariant(block):
                        plain = result["plain"]
                        digest = hashlib.sha256(plain).hexdigest()
                        if digest not in binary_groups:
                            binary_groups[digest] = {"plain": plain, "solutions": set(), "extra": {}}
                        binary_groups[digest]["solutions"].update(
                            (solution["c0"], solution["t"]) for solution in result["solutions"]
                        )
                        binary_groups[digest]["extra"] = {
                            "binary_marker": "810a29",
                            "first_0x84_offset": result["first_0x84_offset"],
                            "pre_marker_u32_groups": result["pre_marker_u32_groups"],
                            "first_occurrence_permutation": result["first_occurrence_permutation"],
                        }
                    for digest in sorted(binary_groups):
                        group = binary_groups[digest]
                        entry["matches"].append(
                            make_match(
                                group["plain"],
                                group["solutions"],
                                "binary_invariant",
                                reference,
                                extra=group["extra"],
                            )
                        )
                if not entry["matches"]:
                    reference_groups = {}
                    for plain in reference_by_length.get(length, set()):
                        solutions = solve_reduced(block, plain)
                        if not solutions:
                            continue
                        for solution in solutions:
                            if crypt_block(block, solution["t"], solution["c0"], 0) != plain:
                                raise ValueError("reference transform validation failed")
                        digest = hashlib.sha256(plain).hexdigest()
                        if digest not in reference_groups:
                            reference_groups[digest] = {"plain": plain, "solutions": set()}
                        reference_groups[digest]["solutions"].update(
                            (solution["c0"], solution["t"]) for solution in solutions
                        )
                    for digest in sorted(reference_groups):
                        group = reference_groups[digest]
                        entry["matches"].append(
                            make_match(
                                group["plain"],
                                group["solutions"],
                                "reference_literal",
                                reference,
                            )
                        )
                if entry["matches"]:
                    entry["search_status"] = "recovered"
            entries.append(entry)

    recovered = [entry for entry in entries if entry["matches"]]
    all_matches = [match for entry in recovered for match in entry["matches"]]
    report = {
        "schema": 1,
        "scope": "Unique canonical 0x3f/0xb8 header chains in otherwise unclassified gaps, with preserved-buffer, reference-literal, and binary-invariant matches; not actual per-block K/y parameter recovery or a complete archive decoder",
        "source": "artifacts/large_buffer_copy_source.bin",
        "source_sha256": hashlib.sha256(source).hexdigest(),
        "canonical_header_candidate_count": len(candidates),
        "exact_gap_count": len(chains),
        "entry_count": len(entries),
        "recovered_entry_count": len(recovered),
        "unresolved_entry_count": len(entries) - len(recovered),
        "short_block_entry_count": sum(entry["length"] < 4 for entry in entries),
        "buffer_match_count": sum(len(match.get("buffer_ids", [])) for match in all_matches),
        "reference_literal_match_count": sum(match["match_source"] == "reference_literal" for match in all_matches),
        "binary_invariant_match_count": sum(match["match_source"] == "binary_invariant" for match in all_matches),
        "match_record_count": len(all_matches),
        "unique_plaintext_count": len({match["plain_sha256"] for match in all_matches}),
        "printable_entry_count": sum(any(match["printable_text"] is not None for match in entry["matches"]) for entry in recovered),
        "reference_corroborated_entry_count": sum(
            any(match["reference_corroborated"] for match in entry["matches"]) for entry in recovered
        ),
        "parameter_scope": "Each solution is (c0, t=K XOR y); K=t and y=0 is only a verified equivalent representation, not the original encoder parameters",
        "chains": chains,
        "entries": entries,
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

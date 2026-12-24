#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path


ARTIFACTS = Path(__file__).resolve().parent / "artifacts"
GROUP_ORDERS = {1: (0,), 2: (0, 1), 3: (0, 2, 1), 4: (3, 1, 0, 2)}
EXPECTED_STRINGS = {
    "Alphabet",
    "CaramelTrail",
    "north",
    "claimQuest",
    "6M Wins",
    "southwest",
    "Fail",
    "number",
    "PurpleTrail",
    "SpeedGameUI",
    "8.5B Wins",
    "trailPrices",
    "Larper",
    "Bypass Walkspeed",
    "HumanoidRootPart",
    "ChocolateAura",
    "delay",
    "WaitForChild",
    "Cosmic",
    "StartY",
    "Settings",
    "Routes",
    "250K Wins",
    "check_key?key=",
    "CheckerKey",
    "GetService",
    "Unloaded",
    "Stage10Bridge",
    "SendKeyEvent",
    "WinBlock23",
    "TouchInterest",
    "AnimationId",
    "ModalsFrame",
    "TimerPart",
    "Keyboard",
    "Update",
    "AssemblyLinearVelocity",
    "ResetOnSpawn",
    "Sold out",
    "CorridorTrap",
    "SkipWalls",
    "UserInputType",
    "EverythingElse",
    "Player not near spawn, checking for 3 seconds...",
    "Touched",
    "Merge",
}


class Verification:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.checks = 0

    def check(self, name: str, condition: bool) -> None:
        self.checks += 1
        if not condition:
            self.failures.append(name)

    def equal(self, name: str, actual, expected) -> None:
        self.check(name, actual == expected)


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


def reduced_solutions(block: bytes, plain: bytes) -> list[dict[str, int]]:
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


def main() -> int:
    v = Verification()
    report = json.loads((ARTIFACTS / "nonwrite_recovery.json").read_text())
    source = (ARTIFACTS / "large_buffer_copy_source.bin").read_bytes()
    reference = (ARTIFACTS / "reference_recovered.lua").read_bytes()
    buffers = load_buffers()
    entries = {entry["header_offset"]: entry for entry in report["entries"]}

    v.equal("nonwrite source hash", report["source_sha256"], hashlib.sha256(source).hexdigest())
    v.equal("nonwrite exact gaps", report["exact_gap_count"], 30)
    v.equal("nonwrite entries", report["entry_count"], 50)
    v.equal("nonwrite recovered entries", report["recovered_entry_count"], 47)
    v.equal("nonwrite unresolved entries", report["unresolved_entry_count"], 3)
    v.equal("nonwrite short entries", report["short_block_entry_count"], 3)
    v.equal("nonwrite buffer matches", report["buffer_match_count"], 77)
    v.equal("nonwrite reference matches", report["reference_literal_match_count"], 19)
    v.equal("nonwrite binary matches", report["binary_invariant_match_count"], 1)
    v.equal("nonwrite match records", report["match_record_count"], 47)
    v.equal("nonwrite unique plaintexts", report["unique_plaintext_count"], 47)
    v.equal("nonwrite printable entries", report["printable_entry_count"], 46)
    v.equal("nonwrite reference entries", report["reference_corroborated_entry_count"], 46)
    v.equal("nonwrite chains", len(report["chains"]), 30)
    v.check("nonwrite parameter scope", "not the original encoder parameters" in report["parameter_scope"])

    for chain in report["chains"]:
        path = [entries[offset] for offset in chain["entry_header_offsets"]]
        v.equal("nonwrite chain start", path[0]["header_offset"], chain["start"])
        v.equal("nonwrite chain end", path[-1]["data_end"], chain["end"])
        for previous, current in zip(path, path[1:]):
            v.equal("nonwrite chain continuity", previous["data_end"], current["header_offset"])
        for entry in path:
            v.equal("nonwrite entry length", entry["data_end"] - entry["data_offset"], entry["length"])
            v.equal(
                "nonwrite header encoding",
                source[entry["header_offset"] : entry["data_offset"]].hex(),
                entry["header_hex"],
            )
            v.equal(
                "nonwrite canonical varint",
                put_varint(entry["length"]).hex(),
                entry["header_hex"][2:],
            )

    recovered_strings = set()
    match_count = 0
    unique_hashes = set()
    for entry in report["entries"]:
        block = source[entry["data_offset"] : entry["data_end"]]
        v.equal("nonwrite source block hash", hashlib.sha256(block).hexdigest(), entry["source_block_sha256"])
        if entry["matches"]:
            v.equal("nonwrite recovered status", entry["search_status"], "recovered")
        elif entry["length"] < 4:
            v.equal("nonwrite short status", entry["search_status"], "underdetermined_short_block")
        else:
            v.equal("nonwrite unresolved status", entry["search_status"], "unresolved")
        for match in entry["matches"]:
            match_count += 1
            unique_hashes.add(match["plain_sha256"])
            plain = bytes.fromhex(match["plaintext_hex"])
            v.equal("nonwrite plaintext hash", hashlib.sha256(plain).hexdigest(), match["plain_sha256"])
            v.check(
                "nonwrite match source",
                match["match_source"] in {"preserved_buffer", "reference_literal", "binary_invariant"},
            )
            for buffer_id in match.get("buffer_ids", []):
                candidate = buffers[buffer_id - 1]
                v.equal("nonwrite buffer length", len(candidate), entry["length"])
                v.equal("nonwrite buffer plaintext", candidate, plain)
                v.equal("nonwrite buffer hash", hashlib.sha256(candidate).hexdigest(), match["plain_sha256"])
            if match["match_source"] == "preserved_buffer":
                v.check("nonwrite buffer provenance", bool(match.get("buffer_ids")))
            else:
                v.check("nonwrite non-buffer provenance", not match.get("buffer_ids"))
            expected_solutions = reduced_solutions(block, plain)
            v.equal("nonwrite reduced solutions", match["solutions"], expected_solutions)
            for solution in match["solutions"]:
                v.equal(
                    "nonwrite equivalent transform",
                    crypt_block(block, solution["t"], solution["c0"], 0),
                    plain,
                )
            printable = all(32 <= byte < 127 or byte in (9, 10, 13) for byte in plain)
            text = plain.decode("ascii") if printable else None
            v.equal("nonwrite printable text", match["printable_text"], text)
            corroborated = bool(text is not None and text.encode("ascii") in reference)
            v.equal("nonwrite reference flag", match["reference_corroborated"], corroborated)
            if match["match_source"] == "reference_literal":
                v.check("nonwrite literal in reference", plain in reference)
            if match["match_source"] == "binary_invariant":
                marker_position = plain.find(b"\x84")
                v.equal("nonwrite binary marker offset", match["first_0x84_offset"], marker_position)
                v.equal("nonwrite binary groups", match["pre_marker_u32_groups"], (marker_position - 11) // 4)
                seen = set()
                permutation = []
                for value in plain:
                    if 17 <= value <= 32 and value not in seen:
                        seen.add(value)
                        permutation.append(value)
                v.equal("nonwrite binary permutation", match["first_occurrence_permutation"], permutation)
                v.check("nonwrite binary complete permutation", sorted(permutation) == list(range(17, 33)))
                v.equal("nonwrite binary marker", plain[8:11], bytes.fromhex("810a29"))
            if text is not None:
                recovered_strings.add(text)
                v.check("nonwrite reference text", text.encode("ascii") in reference)
    v.equal("nonwrite match records", match_count, 47)
    v.equal("nonwrite unique hashes", len(unique_hashes), 47)
    v.equal("nonwrite expected strings", recovered_strings, EXPECTED_STRINGS)

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures[:20]:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} non-write recovery checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

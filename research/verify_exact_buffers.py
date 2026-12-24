#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import os
import struct
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ARTIFACT = ROOT / "artifacts/exact_buffer_containers.json"
SCRIPT = ROOT / "scripts/analyze_exact_buffers.py"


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


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main() -> int:
    v = Verification()
    result = subprocess.run(
        [sys.executable, str(SCRIPT)],
        cwd=ROOT,
        env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"),
        capture_output=True,
    )
    v.equal("analysis return code", result.returncode, 0)
    v.equal("analysis stderr", result.stderr, b"")
    v.equal("byte-for-byte artifact regeneration", result.stdout, ARTIFACT.read_bytes())
    report = json.loads(ARTIFACT.read_text())
    v.equal("schema", report["schema"], 1)
    v.check("scope excludes body decoder", "record-body semantics" in report["scope"] and "not recovered" in report["scope"])
    v.check("normalization warning", "not independent proof" in report["container_model"]["normalization_scope"])

    summary = report["summary"]
    expected_summary = {
        "marker_buffer_count": 282,
        "archive_mapped_exact_match_count": 281,
        "independent_reference_match_count": 1,
        "independent_reference_buffer_id": 622,
        "independent_reference_sha256": "c4944ef0e12170cba9b66982ea36408b32ed2600fe973d25d52e0d68ec1a9267",
        "unique_tail_candidate_count": 282,
        "normalized_header_match_count": 282,
        "normalized_tail_signature_match_count": 282,
        "four_byte_aligned_intermediate_count": 282,
        "unique_marker_buffer_hash_count": 282,
    }
    for key, expected in expected_summary.items():
        v.equal(key, summary[key], expected)

    packed = (ROOT / "artifacts/all_buffers.bin").read_bytes()
    index = json.loads((ROOT / "artifacts/all_buffers_index.json").read_text())
    buffers = []
    for entry in index:
        offset = entry["offset"]
        length = entry["length"]
        buffers.append(packed[offset + 4 : offset + 4 + length])
    records = report["records"]
    v.equal("record rows", len(records), 282)
    seen = set()
    for row in records:
        buffer_id = row["buffer_id"]
        buffer = buffers[buffer_id - 1]
        seen.add(buffer_id)
        v.check(f"buffer {buffer_id} hash", sha256(buffer) == row["sha256"] == index[buffer_id - 1]["sha256"])
        v.equal(f"buffer {buffer_id} marker", buffer[8:11], bytes.fromhex("810a29"))
        count = struct.unpack_from("<I", buffer, 11)[0]
        v.equal(f"buffer {buffer_id} count", row["count"], count)
        end = 15 + 4 * count
        v.equal(f"buffer {buffer_id} region end", row["word_region_end"], end)
        tail = row["tail_offset"]
        candidates = [
            p
            for p in range(end, len(buffer) - 8)
            if buffer[p] == 0x84 and all(17 <= buffer[p + 3 + j] <= 32 for j in range(6))
        ]
        v.equal(f"buffer {buffer_id} unique tail", candidates, [tail])
        v.equal(f"buffer {buffer_id} intermediate", row["intermediate_bytes"], tail - end)
        v.check(f"buffer {buffer_id} alignment", (tail - end) % 4 == 0)
        normalized = row["normalized_tail_hex"]
        v.equal(f"buffer {buffer_id} normalized header", row["normalized_header_hex"], "0001020304050607810a29")
        v.check(f"buffer {buffer_id} normalized tail", normalized[:2] == "84" and normalized[6:] == "08090a0b0c0d")
        if row["archive_match"] is not None:
            v.equal(f"buffer {buffer_id} archive hash", row["archive_match"]["plaintext_sha256"], row["sha256"])
    v.equal("unique buffer IDs", len(seen), 282)
    v.equal("archive mapped rows", sum(row["archive_match"] is not None for row in records), 281)
    v.equal("independent reference row", [row["buffer_id"] for row in records if row["archive_match"] is None], [622])

    examples = {
        622: (156, 639, 783, 144),
        637: (183, 747, 923, 176),
        645: (16, 79, 95, 16),
        651: (2, 23, 23, 0),
        675: (3, 27, 35, 8),
        1031: (3124, 12511, 20183, 7672),
    }
    by_id = {row["buffer_id"]: row for row in records}
    for buffer_id, values in examples.items():
        row = by_id[buffer_id]
        actual = (row["count"], row["word_region_end"], row["tail_offset"], row["intermediate_bytes"])
        v.equal(f"example {buffer_id}", actual, values)

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures[:30]:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} exact-buffer container checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

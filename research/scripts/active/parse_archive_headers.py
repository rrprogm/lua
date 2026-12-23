#!/usr/bin/env python3
"""List big-endian 7-bit-varint headers around recovered large-buffer writes."""

from __future__ import annotations

import json
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[2]
ARTIFACTS = RESEARCH / "artifacts"


def read_varint(data: bytes, position: int) -> tuple[int | None, int]:
    value = 0
    start = position
    while position < len(data) and position - start < 10:
        byte = data[position]
        position += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, position
    return None, position


def headers_for(data: bytes, start: int, length: int) -> list[dict[str, object]]:
    result = []
    for header in range(max(0, start - 8), start):
        value, end = read_varint(data, header + 1)
        if value == length and end == start:
            result.append({"header_offset": header, "header_hex": data[header:start].hex()})
    return result


def main() -> None:
    data = (ARTIFACTS / "large_buffer_copy_source.bin").read_bytes()
    rows = json.loads((ARTIFACTS / "block_solutions_general.json").read_text())
    groups = sorted({(row["start"], row["len"]) for row in rows})
    for index, (start, length) in enumerate(groups):
        end = start + length
        next_start = groups[index + 1][0] if index + 1 < len(groups) else len(data)
        headers = headers_for(data, start, length)
        print(
            f"{start} {length} end={end} next={next_start} "
            f"gap={next_start - end} headers={headers}"
        )


if __name__ == "__main__":
    main()

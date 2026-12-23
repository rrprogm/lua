#!/usr/bin/env python3
"""Verify the original sample's static payload substitution and buffer composition."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[2]
ARTIFACTS = RESEARCH / "artifacts"
SOURCE_SHA256 = "d317134b7056cc2e39ca598620fc3eeb67b01f9ad5ac5fb46c1871895918490c"


def skip_space(data: bytes, position: int) -> int:
    while position < len(data) and data[position] in b" \t\r\n\f\v":
        position += 1
    return position


def read_quoted(data: bytes, position: int) -> tuple[bytes, int]:
    quote = data[position]
    if quote not in (ord('"'), ord("'")):
        raise ValueError(f"expected quoted string at {position}")
    position += 1
    output = bytearray()
    simple = {
        ord("a"): 7,
        ord("b"): 8,
        ord("f"): 12,
        ord("n"): 10,
        ord("r"): 13,
        ord("t"): 9,
        ord("v"): 11,
        ord("\\"): 92,
        ord('"'): 34,
        ord("'"): 39,
        ord("\n"): 10,
        ord("\r"): 13,
    }
    while position < len(data):
        value = data[position]
        position += 1
        if value == quote:
            return bytes(output), position
        if value != ord("\\"):
            output.append(value)
            continue
        if position >= len(data):
            raise ValueError("unfinished string escape")
        escape = data[position]
        position += 1
        if escape in simple:
            output.append(simple[escape])
        elif escape == ord("z"):
            position = skip_space(data, position)
        elif escape == ord("x"):
            output.append(int(data[position : position + 2], 16))
            position += 2
        elif escape == ord("u") and position < len(data) and data[position] == ord("{"):
            end = data.index(ord("}"), position + 1)
            output.extend(chr(int(data[position + 1 : end], 16)).encode("utf-8"))
            position = end + 1
        elif ord("0") <= escape <= ord("9"):
            digits = bytearray([escape])
            while position < len(data) and len(digits) < 3 and ord("0") <= data[position] <= ord("9"):
                digits.append(data[position])
                position += 1
            output.append(int(digits) & 255)
        else:
            output.append(escape)
    raise ValueError("unfinished quoted string")


def read_substitutions(data: bytes) -> dict[bytes, bytes]:
    marker = b"Fj={"
    position = data.index(marker) + len(marker)
    result: dict[bytes, bytes] = {}
    while True:
        position = skip_space(data, position)
        if data[position] == ord("}"):
            return result
        if data[position] != ord("["):
            raise ValueError(f"expected substitution key at {position}")
        key, position = read_quoted(data, position + 1)
        position = skip_space(data, position)
        if data[position] != ord("]"):
            raise ValueError(f"expected closing key bracket at {position}")
        position = skip_space(data, position + 1)
        if data[position] != ord("="):
            raise ValueError(f"expected substitution assignment at {position}")
        value, position = read_quoted(data, skip_space(data, position + 1))
        if len(key) != 1 or len(value) != 5:
            raise ValueError("unexpected substitution shape")
        result[key] = value
        position = skip_space(data, position)
        if data[position] == ord(","):
            position += 1
        elif data[position] != ord("}"):
            raise ValueError(f"expected substitution separator at {position}")


def read_payload(data: bytes) -> bytes:
    marker = b"Ej=[=["
    start = data.index(marker) + len(marker)
    end = data.index(b"]=]", start)
    payload = data[start:end]
    if not payload.startswith(b"LPH%"):
        raise ValueError("payload marker is not LPH%")
    return payload


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("sample", type=Path, help="path to the original reference sample")
    args = parser.parse_args()
    source = args.sample.read_bytes()
    if hashlib.sha256(source).hexdigest() != SOURCE_SHA256:
        raise ValueError("reference sample hash mismatch")
    payload = read_payload(source)
    substitutions = read_substitutions(source)
    transformed = bytearray()
    replacements = 0
    for value in payload[4:]:
        replacement = substitutions.get(bytes([value]))
        if replacement is None:
            transformed.append(value)
        else:
            transformed.extend(replacement)
            replacements += 1
    outer = (ARTIFACTS / "outer_input.bin").read_bytes()
    if bytes(transformed) != outer:
        raise ValueError("static substitution does not match outer_input.bin")
    decoded = (ARTIFACTS / "decoded_payload.bin").read_bytes()
    stage1 = (ARTIFACTS / "stage1_input.bin").read_bytes()
    expected_stage1 = decoded[76189:] + outer[305368:-1]
    if stage1 != expected_stage1:
        raise ValueError("stage-one composition mismatch")
    print(f"OK static payload: {len(payload)} raw bytes, {replacements} substitutions")
    print(f"OK outer input: {len(outer)} bytes, sha256={hashlib.sha256(outer).hexdigest()}")
    print(f"OK stage-one composition: {len(stage1)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

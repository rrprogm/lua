"""Verify the second reference sample's static outer payload and decoder."""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path


SOURCE_SHA256 = "6dd9eb35957f644934b3e7759dcc7b1c32ffb499a47f21504a0001dfc2d037f7"
OUTER_SHA256 = "63d9fe3fcaa0c3e0e12c8f0f23148bd2c18adea1a62738e8cc752c9043d0c990"
DECODED_SHA256 = "995e0a5e5a0480b5cb0c458f7972528c1509756488049d1c1db6deaa4fd74a1b"
IN_PLACE_SHA256 = "82a949a601ce80d6400db48a9e81aa4a9b89d4254f70cc4e89de201bfb8381e2"
COPY_SLICE_SHA256 = "b47d96186af3437baf8f5741420b7a84bbc6a4e6540a949dedafcb9a29f3a6fb"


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


def read_payload(data: bytes) -> bytes:
    marker = b"ti=[==["
    start = data.index(marker) + len(marker)
    end = data.index(b"]==]", start)
    payload = data[start:end]
    if not payload.startswith(b"LPH%"):
        raise ValueError("payload marker is not LPH%")
    return payload


def read_substitutions(data: bytes) -> dict[bytes, bytes]:
    marker = b"Zi={"
    position = data.index(marker) + len(marker)
    result: dict[bytes, bytes] = {}
    while True:
        position = skip_space(data, position)
        if data[position] == ord("}"):
            return result
        if data[position] == ord("["):
            key, position = read_quoted(data, position + 1)
            position = skip_space(data, position)
            if data[position] != ord("]"):
                raise ValueError("expected closing substitution key bracket")
            position = skip_space(data, position + 1)
        else:
            start = position
            while position < len(data) and (data[position] in b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_"):
                position += 1
            if start == position:
                raise ValueError(f"expected substitution key at {position}")
            key = data[start:position]
        if data[position] != ord("="):
            raise ValueError("expected substitution assignment")
        value, position = read_quoted(data, skip_space(data, position + 1))
        if len(key) != 1 or len(value) != 5:
            raise ValueError("unexpected substitution shape")
        result[key] = value
        position = skip_space(data, position)
        if data[position] == ord(","):
            position += 1
        elif data[position] != ord("}"):
            raise ValueError("expected substitution separator")


def decode_outer(encoded: bytes) -> bytes:
    if len(encoded) % 5:
        raise ValueError("outer input is not complete five-byte groups")
    decoded = bytearray()
    for group in range(len(encoded) // 5):
        digits = [value - 33 for value in encoded[group * 5 : group * 5 + 5]]
        if any(not 0 <= digit <= 84 for digit in digits):
            raise ValueError(f"outer digit range at group {group}")
        word = 0
        for index in (2, 3, 0, 1, 4):
            word = (word * 85 + digits[index]) & 0xFFFFFFFF
        decoded.extend(word.to_bytes(4, "little"))
    return bytes(decoded)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def require_equal(name: str, actual: bytes, expected_hash: str, expected_size: int) -> None:
    if len(actual) != expected_size or sha256(actual) != expected_hash:
        raise ValueError(f"{name} mismatch: size={len(actual)}, sha256={sha256(actual)}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("sample", type=Path, help="path to the original Blox Fruit.lua reference sample")
    args = parser.parse_args()
    source = args.sample.read_bytes()
    if sha256(source) != SOURCE_SHA256:
        raise ValueError("reference sample hash mismatch")
    payload = read_payload(source)
    substitutions = read_substitutions(source)
    if len(payload) != 479839 or len(substitutions) != 10:
        raise ValueError("unexpected payload or substitution table size")
    transformed = bytearray()
    replacements = 0
    for value in payload[4:]:
        replacement = substitutions.get(bytes([value]))
        if replacement is None:
            transformed.append(value)
        else:
            transformed.extend(replacement)
            replacements += 1
    outer = bytes(transformed)
    if replacements != 35:
        raise ValueError(f"unexpected replacement count: {replacements}")
    require_equal("outer input", outer, OUTER_SHA256, 479975)
    decoded = decode_outer(outer)
    require_equal("decoded payload", decoded, DECODED_SHA256, 383980)
    in_place = decoded + outer[len(decoded) :]
    require_equal("in-place outer buffer", in_place, IN_PLACE_SHA256, 479975)
    copy_slice = decoded[1240 : 1240 + 78582]
    require_equal("copied decoded slice", copy_slice, COPY_SLICE_SHA256, 78582)
    print(f"OK Blox static payload: {len(payload)} raw bytes, {replacements} substitutions")
    print(f"OK Blox outer input: {len(outer)} bytes, sha256={sha256(outer)}")
    print(f"OK Blox outer decode: {len(decoded)} bytes, sha256={sha256(decoded)}")
    print(f"OK Blox in-place composition: {len(in_place)} bytes, sha256={sha256(in_place)}")
    print(f"OK Blox copied slice: {len(copy_slice)} bytes, sha256={sha256(copy_slice)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

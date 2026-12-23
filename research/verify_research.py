#!/usr/bin/env python3
"""Verify the compact Luraph research artifacts without the original traces."""

from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "artifacts"


class Verification:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.checks = 0

    def check(self, name: str, condition: bool) -> None:
        self.checks += 1
        if not condition:
            self.failures.append(name)

    def equal(self, name: str, actual: bytes, expected: bytes) -> None:
        self.check(name, actual == expected)


def read_artifact(name: str) -> bytes:
    return (ARTIFACTS / name).read_bytes()


def read_json(name: str):
    return json.loads((ARTIFACTS / name).read_text())


def load_buffers() -> list[bytes]:
    packed = read_artifact("all_buffers.bin")
    index = read_json("all_buffers_index.json")
    buffers = []
    for entry in index:
        offset = entry["offset"]
        length = entry["length"]
        if struct.unpack_from("<I", packed, offset)[0] != length:
            raise ValueError(f"bad packed length for buffer {entry['id']}")
        value = packed[offset + 4 : offset + 4 + length]
        if hashlib.sha256(value).hexdigest() != entry["sha256"]:
            raise ValueError(f"bad packed hash for buffer {entry['id']}")
        buffers.append(value)
    return buffers


def rc4_from_captured_sbox(sbox: dict[str, int], length: int) -> bytes:
    state = [sbox[str(i)] for i in range(256)]
    if sorted(state) != list(range(256)):
        raise ValueError("captured RC4 state is not a permutation")
    i = 0
    j = 0
    output = bytearray()
    while len(output) < length:
        for _ in range(4):
            i = (i + 1) & 255
            j = (j + state[i]) & 255
            state[i], state[j] = state[j], state[i]
            output.append(state[(state[i] + state[j]) & 255])
    return bytes(output[:length])


def recurrence(length: int, initial: int) -> bytes:
    state = initial
    output = bytearray()
    for _ in range(length):
        value = (15 + 133 * state) & 255
        output.append(value)
        state = value
    return bytes(output)


def xor_bytes(left: bytes, right: bytes) -> bytes:
    if len(left) != len(right):
        raise ValueError("XOR inputs have different lengths")
    return bytes(a ^ b for a, b in zip(left, right))


def verify_outer(v: Verification) -> None:
    encoded = read_artifact("outer_input.bin")
    expected = read_artifact("decoded_payload.bin")
    v.check("outer input length", len(encoded) == 381710)
    v.check("outer output length", len(expected) == 305368)
    if len(encoded) % 5:
        v.check("outer input is complete groups", False)
        return
    decoded = bytearray()
    for group in range(len(encoded) // 5):
        digits = [value - 38 for value in encoded[group * 5 : group * 5 + 5]]
        if any(not 0 <= digit <= 84 for digit in digits):
            v.check(f"outer digit range at group {group}", False)
            return
        word = 0
        for index in (4, 1, 0, 3, 2):
            word = (word * 85 + digits[index]) & 0xFFFFFFFF
        decoded.extend(word.to_bytes(4, "little"))
    v.equal("outer base85-style decode", bytes(decoded), expected)


def verify_rc4_and_stage_two(v: Verification, buffers: list[bytes]) -> None:
    source = read_artifact("stage1_input.bin")
    transformed = read_artifact("stage1_output.bin")
    keystream = read_artifact("rc4_keystream.bin")
    v.check("stage one lengths", len(source) == len(transformed) == len(keystream) == 305520)
    v.equal("stage one XOR", xor_bytes(source, keystream), transformed)
    regenerated = rc4_from_captured_sbox(read_json("rc4_Sbox.json"), len(keystream))
    v.equal("RC4 PRGA from captured S-box", regenerated, keystream)

    stage2_source = read_artifact("stage2_input.bin")
    stage2_transformed = read_artifact("stage2_output.bin")
    stage2_key = read_artifact("stage2_keystream.bin")
    v.check(
        "stage two lengths",
        len(stage2_source) == len(stage2_transformed) == len(stage2_key) == 11684,
    )
    v.equal("stage two XOR", xor_bytes(stage2_source, stage2_key), stage2_transformed)
    v.equal("stage two source slice", stage2_source, transformed[194 : 194 + len(stage2_source)])
    full_stage2 = read_artifact("stage2_output_buffer.bin")
    v.check("stage two full buffer length", len(full_stage2) == 11686)
    v.equal("stage two full buffer prefix", full_stage2[:11684], stage2_transformed)
    v.equal("stage two trailing bytes", full_stage2[-2:], b"\xf6\xf6")
    v.equal("stage two buffer matches packed capture", full_stage2, buffers[595])


def verify_stage_one_composition(v: Verification) -> None:
    decoded = read_artifact("decoded_payload.bin")
    outer = read_artifact("outer_input.bin")
    stage1 = read_artifact("stage1_input.bin")
    v.equal("stage one input composition", stage1, decoded[76189:] + outer[305368:-1])


def verify_ur(v: Verification) -> None:
    copy_source = read_artifact("large_buffer_copy_source.bin")
    cipher = read_artifact("ur_input_2087.bin")
    expected_e = read_artifact("recurrence_2087.bin")
    plain = read_artifact("recovered_2087.bin")
    v.check("ur input length", len(cipher) == 2087)
    v.equal("ur exact source offset", cipher, copy_source[173441 : 173441 + 2087])
    generated_e = recurrence(len(cipher), 71)
    v.equal("ur recurrence", generated_e, expected_e)
    v.equal("ur plaintext transform", xor_bytes(xor_bytes(cipher, expected_e), bytes([135]) * len(cipher)), plain)


def verify_blocks(v: Verification, buffers: list[bytes]) -> None:
    copy_source = read_artifact("large_buffer_copy_source.bin")
    rows = read_json("block_solutions_general.json")
    unmatched = read_json("unmatched_blocks_general.json")
    v.check("large buffer solutions", len(rows) == 1218)
    v.check("large buffer unique write runs", len({row["start"] for row in rows}) == 391)
    v.check("large buffer unmatched runs", len(unmatched) == 1)
    if unmatched:
        v.check(
            "remaining unmatched run identity",
            unmatched[0]["start"] == 189 and unmatched[0]["len"] == 86,
        )
    for number, row in enumerate(rows, 1):
        length = row["len"]
        start = row["start"]
        constants = row["K"]
        if len(constants) != 1:
            v.check(f"block {number} has one XOR constant", False)
            continue
        plain = buffers[row["buffer_id"] - 1]
        if len(plain) != length or hashlib.sha256(plain).hexdigest() != row["plain_sha"]:
            v.check(f"block {number} plaintext capture", False)
            continue
        prefill = xor_bytes(copy_source[start : start + length], bytes([constants[0]]) * length)
        generated = recurrence(length, row["c0"])
        expected = xor_bytes(prefill, xor_bytes(generated, bytes([row["y"]]) * length))
        v.equal(f"block {number} transform", expected, plain)


def verify_manifest(v: Verification) -> None:
    manifest = ARTIFACTS / "SHA256SUMS.txt"
    if not manifest.exists():
        v.check("artifact manifest exists", False)
        return
    for line in manifest.read_text().splitlines():
        fields = line.split()
        if len(fields) == 4 and fields[0] == "artifact":
            _, name, size, digest = fields
            path = ARTIFACTS / name
            v.check(f"manifest file {name}", path.is_file())
            if path.is_file():
                data = path.read_bytes()
                v.check(f"manifest size {name}", len(data) == int(size))
                v.check(f"manifest hash {name}", hashlib.sha256(data).hexdigest() == digest)
    reference = ARTIFACTS / "reference_recovered.lua"
    v.check(
        "reference recovered hash",
        hashlib.sha256(reference.read_bytes()).hexdigest()
        == "c1015ed64d7987897518c45510490c4e2e64d5b65f2efcf4e18521006b07c82e",
    )


def main() -> int:
    verification = Verification()
    try:
        buffers = load_buffers()
        verification.check("all final buffers", len(buffers) == 5934)
    except (OSError, ValueError, KeyError, IndexError) as error:
        print(f"FAIL packed buffers: {error}")
        return 1
    verify_outer(verification)
    verify_rc4_and_stage_two(verification, buffers)
    verify_stage_one_composition(verification)
    verify_ur(verification)
    verify_blocks(verification, buffers)
    verify_manifest(verification)
    if verification.failures:
        print(f"FAIL {len(verification.failures)} of {verification.checks} checks")
        for failure in verification.failures[:20]:
            print(f"  {failure}")
        if len(verification.failures) > 20:
            print(f"  ... {len(verification.failures) - 20} more")
        return 1
    print(f"OK {verification.checks} checks; 5,934 buffers and 1,218 block solutions verified")
    return 0


if __name__ == "__main__":
    sys.exit(main())

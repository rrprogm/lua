#!/usr/bin/env python3
"""Replay the preserved raw_18 CFG and check its simplified hash formula."""

from __future__ import annotations

import json

from raw_cfg_replay import RawCFG


INPUTS = ["", "a", "abc", "hello"]
EXPECTED_STEPS = [130, 223, 409, 595]


def simplified(data):
    value = 2166136261
    for byte in data:
        value = ((value ^ byte) * 16777619) & 0xFFFFFFFF
    return value ^ 1902236191


def main():
    results = []
    for text, expected_steps in zip(INPUTS, EXPECTED_STEPS):
        data = text.encode("latin1")
        guest = RawCFG(18, 11, vararg=text)
        guest.run(114, 12)
        actual = guest.R[20]
        expected = simplified(data)
        if actual != expected or len(guest.path) != expected_steps:
            raise ValueError(
                f"raw_18 mismatch for {text!r}: {actual} != {expected}, "
                f"steps {len(guest.path)} != {expected_steps}"
            )
        results.append(
            {
                "input": text,
                "output": actual,
                "output_hex": f"0x{actual:08x}",
                "steps": len(guest.path),
            }
        )
    print(
        json.dumps(
            {
                "schema": 1,
                "scope": "raw_18 CFG replay only; no link to the key-table producer is claimed",
                "formula": "h=2166136261; for each byte b: h=((h XOR b)*16777619) mod 2^32; return h XOR 1902236191",
                "results": results,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()

#!/usr/bin/env python3

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


ARTIFACTS = Path(__file__).resolve().parent / "artifacts"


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


def read_json(name: str):
    return json.loads((ARTIFACTS / name).read_text())


def main() -> int:
    v = Verification()
    key = (ARTIFACTS / "keygen_265_key_verified.bin").read_bytes()
    key_hex = (ARTIFACTS / "keygen_265_key_verified.txt").read_text().strip()
    final_s = (ARTIFACTS / "keygen_265_final_s.bin").read_bytes()
    stage2_key = bytes.fromhex((ARTIFACTS / "stage2_key.txt").read_text().strip())
    source = read_json("keygen_source_arrays.json")
    summary = read_json("keygen_construction_summary.json")
    callstack = (ARTIFACTS / "keygen_callstack_callstack1_62646.txt").read_text()

    v.equal("key table length", len(key), 265)
    v.equal(
        "key table hash",
        hashlib.sha256(key).hexdigest(),
        "bba3b9a7ada315bd6bf50e79d0d9835450a766d7cdcae8eed8764e37a8de4691",
    )
    v.equal("key table hex", bytes.fromhex(key_hex), key)
    v.equal("final S-box length", len(final_s), 256)
    v.equal("final S-box permutation", sorted(final_s), list(range(256)))
    v.equal(
        "final S-box hash",
        hashlib.sha256(final_s).hexdigest(),
        "284476d6a93ad247c1757c9be5395255c42e08c2453d660710ff0396a530ef3c",
    )
    v.equal("stage-2 key length", len(stage2_key), 44)
    v.equal(
        "stage-2 key hash",
        hashlib.sha256(stage2_key).hexdigest(),
        "18bd077df1b9ffb8114805bb1698a1936636d632e89726c0ee626f23f5874567",
    )

    arrays = source["arrays"]
    for name in ("o", "L", "K", "q"):
        v.equal(f"{name} array length", len(arrays[name]), 257)
    v.equal("source PC", source["source_pc"], 1780)
    v.equal("source index base", source["index_base"], 1)
    v.equal(
        "call-stack summary file",
        summary["later_word_path"]["callstack_file"],
        "keygen_callstack_callstack1_62646.txt",
    )
    v.check(
        "call-stack FRAME records",
        all(record in callstack for record in ("FRAME 0", "FRAME 1", "FRAME 2", "savedpc=508", "savedpc=7890", "savedpc=870")),
    )
    v.check("call-stack target value", "3338305603" in callstack)

    for number, example in enumerate(summary["word_recurrence"]["examples"], 1):
        product = arrays["K"][example["pg_mul"] - 1] * example["previous_word"]
        total = product + arrays["L"][example["pg_add"] - 1]
        result = total % arrays["q"][example["pg_mod"] - 1]
        v.equal(f"word example {number} K", arrays["K"][example["pg_mul"] - 1], example["K"])
        v.equal(f"word example {number} L", arrays["L"][example["pg_add"] - 1], example["L"])
        v.equal(f"word example {number} q", arrays["q"][example["pg_mod"] - 1], example["q"])
        v.equal(f"word example {number} product", product, example["product"])
        v.equal(f"word example {number} sum", total, example["sum"])
        v.equal(f"word example {number} result", result, example["result"])

    first_word = summary["word_recurrence"]["examples"][1]["result"]
    v.equal("first serialized word", key[:4], first_word.to_bytes(4, "little"))
    later = summary["later_word_path"]["example"]
    v.equal("later full-width word", key[81:85], later["word"].to_bytes(4, "little"))
    v.equal("later full-width word hex", key[81:85].hex(), later["bytes_hex"])

    nine_words = [
        23634,
        4100699878,
        1324781823,
        4190233143,
        1461192202,
        1156111803,
        1648071879,
        368595639,
        1371886709,
    ]
    nine_serialized = b"".join(word.to_bytes(4, "little") for word in nine_words)
    v.equal("nine-word little-endian embedding", key[228:264], nine_serialized)
    v.equal("final table byte", key[264], 197)

    serialization_entries: list[int] = []
    for run in summary["serialization"]["word_runs"]:
        v.equal(
            f"word run width {run['first']}",
            run["last"] - run["first"] + 1,
            run["words"] * 4,
        )
        serialization_entries.extend(range(run["first"], run["last"] + 1))
    for run in summary["serialization"]["byte_runs"]:
        v.equal(
            f"byte run width {run['first']}",
            run["last"] - run["first"] + 1,
            run["bytes"],
        )
        serialization_entries.extend(range(run["first"], run["last"] + 1))
    v.equal("serialization coverage", sorted(serialization_entries), list(range(1, 265)))

    construction_entries: list[int] = []
    for run in summary["construction_runs"]:
        construction_entries.extend(range(run["first"], run["last"] + 1))
    v.equal("construction coverage", sorted(construction_entries), list(range(1, 265)))

    if v.failures:
        print(f"FAIL {len(v.failures)} of {v.checks} checks")
        for failure in v.failures:
            print(f"  {failure}")
        return 1
    print(f"OK {v.checks} key-generation checks")
    return 0


if __name__ == "__main__":
    sys.exit(main())

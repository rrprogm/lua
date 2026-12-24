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

    guest = read_json("keygen_guest_vm_replay.json")
    expected_chain = [
        [112216433, 16508204],
        [180547503, 167496318],
        [122146949, 21864056],
    ]
    v.equal("guest replay chain", [item["outputs"] for item in guest["chain"]], expected_chain)
    v.equal("guest replay next frame", guest["next_frame_probe"]["outputs"], [104385235, 97919802])
    v.check("guest replay scope", "not a complete 265-byte replay" in guest["scope"])

    raw18 = read_json("raw18_replay.json")
    v.equal(
        "raw18 outputs",
        [item["output"] for item in raw18["results"]],
        [4034744282, 2507012915, 1797667604, 1056898740],
    )
    v.equal("raw18 steps", [item["steps"] for item in raw18["results"]], [130, 223, 409, 595])
    v.check("raw18 scope", "no link to the key-table producer" in raw18["scope"])

    stream = read_json("keygen_setlist_stream.json")
    v.equal("SETLIST word candidates", stream["word_candidate_count"], 40)
    v.equal("SETLIST matched words", stream["matched_word_count"], 39)
    v.equal("SETLIST byte events", stream["byte_event_count"], 108)
    v.equal("SETLIST unmatched candidates", stream["unmatched_word_candidates"], [{"seq": 1558671, "value": 4}])
    v.equal(
        "SETLIST ordered stream hash",
        stream["ordered_events_sha256"],
        "231d4cf6d426b93a09dd0fbaf2dbf91897e911eb6143fa709d1bc5c1e592980a",
    )

    counter = read_json("setlist_counter_run.json")
    v.equal("SETLIST counter event count", counter["run"]["event_count"], 19998)
    v.equal("SETLIST counter first value", counter["run"]["first_value"], 1)
    v.equal("SETLIST counter last value", counter["run"]["last_value"], 19998)
    v.check("SETLIST counter exact sequence", counter["run"]["values_are_exact_1_through_19998"])
    v.equal("SETLIST counter following word", counter["following_event"]["value"], 21864056)
    v.equal("SETLIST counter raw5 terminals", counter["raw5_correlation"]["terminal_comparisons"], [19997, 19998])
    v.check("SETLIST counter scope", "not proof of the up3 target" in counter["scope"])
    v.check(
        "SETLIST counter raw18 negative probe",
        all(not item["target_match"] for item in counter["raw18_sequence_probe"]["results"]),
    )

    pg16 = read_json("pg16_replay.json")
    v.equal("Pg16 replay event count", pg16["event_count"], 108)
    v.equal("Pg16 replay run count", pg16["run_count"], 3)
    v.equal("Pg16 replay writer input", pg16["writer"]["input"], "vararg[1]")
    v.equal("Pg16 replay writer index", pg16["writer"]["index_update"], "up1 = up1 + 1")
    v.equal("Pg16 replay writer write", pg16["writer"]["write"], "up2[up1] = input % 256")
    v.equal("Pg16 replay event hash", pg16["events_sha256"], "bc683444bcb80a23d7d234266ed28b2061c5341f96817d5e37b2c346874ffcdf")
    v.equal(
        "Pg16 replay run matches",
        [run["matched_events"] for run in pg16["runs"]],
        [run["event_count"] for run in pg16["runs"]],
    )
    v.check("Pg16 replay scope", "upstream byte producer" in pg16["scope"])

    serializer = read_json("raw9_serializer_replay.json")
    v.equal("raw9 serializer event count", serializer["event_count"], 147)
    v.equal("raw9 serializer word events", serializer["word_event_count"], 39)
    v.equal("raw9 serializer byte events", serializer["byte_event_count"], 108)
    v.equal("raw9 serializer matched events", serializer["matched_event_count"], 147)
    v.equal("raw9 serializer covered entries", serializer["covered_entries"], [1, 264])
    v.equal("raw9 serializer uncovered entries", serializer["uncovered_entries"], [265])
    v.equal(
        "raw9 serializer output hash",
        serializer["output_sha256_entries_1_264"],
        "bdf3334932dcf2cfb88c6ba5b7dfb0f9f31572455a400e855a053a1bdb62a371",
    )
    v.equal(
        "raw9 serializer expected hash",
        serializer["expected_sha256_entries_1_264"],
        serializer["output_sha256_entries_1_264"],
    )
    v.check(
        "raw9 serializer event records",
        all(
            bytes.fromhex(record["output_hex"])
            == key[record["table_entry"] - 1:record["table_entry"] - 1 + record["byte_count"]]
            and record["final_up1"] == record["table_entry"] - 1 + record["byte_count"]
            and record["steps"] == (343 if record["writer"] == "Pg23" else 26)
            and record["return"] == ([52, 90] if record["writer"] == "Pg23" else [52, 28])
            for record in serializer["records"]
        ),
    )
    v.check("raw9 serializer scope", "input-value producer" in serializer["scope"])

    index_evidence = read_json("generator_index_evidence.json")
    v.check(
        "raw5 recursive index evidence",
        any(item.get("operation") == "r5 = r15 + 1" for item in index_evidence["raw_5"]["observations"]),
    )
    v.check("raw5 overlay warning", "different array overlay" in index_evidence["raw_5"]["overlay_warning"])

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

#!/usr/bin/env python3
"""Check the recursive-counter model against preserved raw-5 evidence."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
ARTIFACTS = RESEARCH / "artifacts"
MODULUS = 268435456
ROOT_VARARG = 1
TERMINAL_VARARG = 19998


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_raw_class():
    path = RESEARCH / "scripts/replay_frame_chain.py"
    spec = importlib.util.spec_from_file_location("luraph_raw5", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    class ComputedRaw5(module.Raw5):
        def next_node(self, env, node):
            if env["mode"] == 52 and env["pg"] == 257:
                return (52, env["X"][self.arrays["K"][257 - 1]] + 1)
            return super().next_node(env, node)

    return ComputedRaw5


def apply(transform, state):
    a, b, c, d = transform
    return ((a * state + b) % MODULUS, (c * state + d) % MODULUS)


def invert_state(transform, value):
    _, _, c, d = transform
    return ((value - d) * pow(c, -1, MODULUS)) % MODULUS


def fit_transition(raw, vararg):
    states = [0, 1, 2, 3, 17, 167496318, 123456789, MODULUS - 1]
    results = [raw.run(state, vararg=vararg) for state in states]
    pairs = [result["pair"] for result in results]
    transform = []
    for component in range(2):
        values = [pair[component] for pair in pairs]
        b = values[0]
        a = (values[1] - values[0]) % MODULUS
        if (values[2] - values[1]) % MODULUS != a:
            raise ValueError(f"non-affine component {component} at vararg {vararg}")
        for state, value in zip(states, values):
            if (a * state + b) % MODULUS != value:
                raise ValueError(f"affine validation failed at vararg {vararg}, state {state}")
        transform.extend((a, b))
    return tuple(transform), results


def main():
    raw = load_raw_class()()
    ordinary, ordinary_results = fit_transition(raw, ROOT_VARARG)
    terminal97, results97 = fit_transition(raw, 19997)
    terminal98, results98 = fit_transition(raw, TERMINAL_VARARG)
    if ordinary != (35571, 35565291, 56059189, 242678882):
        raise ValueError("ordinary transition mismatch")
    if terminal97 != (245219, 39957039, 178405277, 103535434):
        raise ValueError("19997 transition mismatch")
    if terminal98 != (149139685, 148190022, 22446747, 187645):
        raise ValueError("19998 transition mismatch")
    if ordinary_results[0]["return"] != [209, 76] or results97[0]["return"] != [209, 177] or results98[0]["return"] != [52, 164]:
        raise ValueError("terminal return mismatch")
    if not any(entry[0] == "call" and entry[1] == 114 and entry[2] == 24 for entry in ordinary_results[0]["log"]):
        raise ValueError("ordinary continuation call missing")
    if raw.arrays["o"][0] != 27 or raw.arrays["L"][0] != 1 or raw.arrays["K"][0] != 15:
        raise ValueError("entry table-constructor overlay mismatch")

    guest = json.loads((ARTIFACTS / "keygen_guest_vm_replay.json").read_text())
    expected_chain = guest["chain"]
    root_output = expected_chain[-1]["outputs"][1]
    state = root_output
    for level in range(ROOT_VARARG, TERMINAL_VARARG):
        transform = terminal97 if level == 19997 else ordinary
        state = invert_state(transform, state)
    initial_state = invert_state(terminal98, state)

    pairs = {}
    state = initial_state
    first, state = apply(terminal98, state)
    pairs[TERMINAL_VARARG] = (first, state)
    for level in range(19997, ROOT_VARARG - 1, -1):
        transform = terminal97 if level == 19997 else ordinary
        first, state = apply(transform, state)
        pairs[level] = (first, state)

    chain = []
    for level, expected in zip((3, 2, 1), expected_chain):
        input_state = pairs[level + 1][1]
        if input_state != expected["initial"] or list(pairs[level]) != expected["outputs"]:
            raise ValueError(f"frame chain mismatch at level {level}")
        chain.append({"level": level, "initial": input_state, "outputs": list(pairs[level])})
    if list(pairs[ROOT_VARARG]) != expected_chain[-1]["outputs"]:
        raise ValueError("root output mismatch")

    counter = json.loads((ARTIFACTS / "setlist_counter_run.json").read_text())
    values = list(range(ROOT_VARARG, TERMINAL_VARARG + 1))
    values_hash = hashlib.sha256(json.dumps(values, separators=(",", ":")).encode()).hexdigest()
    if values_hash != counter["run"]["values_sha256"]:
        raise ValueError("counter sequence hash mismatch")
    if counter["run"]["event_count"] != len(values) or counter["run"]["first_value"] != ROOT_VARARG or counter["run"]["last_value"] != TERMINAL_VARARG:
        raise ValueError("counter domain mismatch")

    key = (ARTIFACTS / "keygen_265_key_verified.bin").read_bytes()
    first_word = int.from_bytes(key[:4], "little")
    if first_word != root_output or counter["following_event"]["value"] != first_word:
        raise ValueError("first serialized word mismatch")
    if counter["following_event"]["next_value"] != 4:
        raise ValueError("first SETLIST pair mismatch")

    report = {
        "schema": 1,
        "scope": "Bounded offline consistency replay of the raw-5 recursive-counter model; not runtime validation, a complete 265-byte replay, or a parity claim",
        "model": "up3 is modeled as a self-recursive continuation from vararg 1 through 19998; its target identity is not independently recovered",
        "sources": {
            "raw5": "probes/raw_5.txt",
            "raw5_sha256": sha256(RESEARCH / "probes/raw_5.txt"),
            "arrays": "artifacts/keygen_source_arrays.json",
            "arrays_sha256": sha256(ARTIFACTS / "keygen_source_arrays.json"),
            "guest_replay": "artifacts/keygen_guest_vm_replay.json",
            "guest_replay_sha256": sha256(ARTIFACTS / "keygen_guest_vm_replay.json"),
            "counter": "artifacts/setlist_counter_run.json",
            "counter_sha256": sha256(ARTIFACTS / "setlist_counter_run.json"),
            "key": "artifacts/keygen_265_key_verified.bin",
            "key_sha256": sha256(ARTIFACTS / "keygen_265_key_verified.bin"),
        },
        "modulus": MODULUS,
        "root_vararg": ROOT_VARARG,
        "terminal_vararg": TERMINAL_VARARG,
        "recursive_call_count": TERMINAL_VARARG - ROOT_VARARG,
        "entry_event_count": len(values),
        "entry_values_sha256": values_hash,
        "derived_initial_state": initial_state,
        "derived_seed_status": "derived by modular inversion from the preserved frame chain; not independent encoder-randomness recovery",
        "transitions": {
            "ordinary": {"vararg": ROOT_VARARG, "coefficients": ordinary, "return": ordinary_results[0]["return"]},
            "terminal_19997": {"vararg": 19997, "coefficients": terminal97, "return": results97[0]["return"]},
            "terminal_19998": {"vararg": TERMINAL_VARARG, "coefficients": terminal98, "return": results98[0]["return"]},
        },
        "frame_chain": chain,
        "root_output": list(pairs[ROOT_VARARG]),
        "first_serialized_word": {
            "value": first_word,
            "little_endian_hex": key[:4].hex(),
            "setlist_sequence": counter["following_event"]["seq"],
            "setlist_pair": [counter["following_event"]["value"], counter["following_event"]["next_value"]],
        },
        "terminal_examples": {
            "19997_at_167496318": results97[-3]["pair"],
            "19998_at_167496318": results98[-3]["pair"],
        },
        "runtime_validated": False,
        "later_word_producers_recovered": False,
        "unresolved": [
            "independent identity and initialization of up3 and the other helper upvalues",
            "the later instruction-array overlay and L/K/O values at index 1496",
            "Pg16 byte production, later full-width words, final entry 265, and encoder randomness",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

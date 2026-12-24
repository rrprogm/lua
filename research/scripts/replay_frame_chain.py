#!/usr/bin/env python3
"""Replay the preserved raw-5 affine frame chain without executing Lua.

This checks the initial frame segment only. It does not reconstruct the complete
265-byte table, identify the later full-width-word producer, or establish parity.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path


RESEARCH = Path(__file__).resolve().parents[1]
MODULUS = 268435456


def lua_truth(value):
    return value is not None and value is not False


def lua_not(value):
    return not lua_truth(value)


class Raw5:
    def __init__(self):
        self.arrays = json.loads((RESEARCH / "artifacts/keygen_source_arrays.json").read_text())["arrays"]
        self.nodes = {}
        current = None
        for line in (RESEARCH / "probes/raw_5.txt").read_text().splitlines():
            match = re.match(r"\[(\d+):(\d+) d\d+\]", line)
            if match:
                current = (int(match.group(1)), int(match.group(2)))
                node = self.nodes.setdefault(current, {"ops": [], "edges": [], "branch": None, "return": False})
                continue
            if current is None:
                continue
            text = line.strip()
            if not text:
                continue
            node = self.nodes[current]
            if text.startswith("if "):
                node["branch"] = text[3:-5].strip()
            elif text.startswith("->"):
                edge = re.match(r"->\s*(\d+):(\d+)", text)
                target = (int(edge.group(1)), int(edge.group(2)))
                if target not in node["edges"]:
                    node["edges"].append(target)
            elif text in ("then", "else", "end"):
                pass
            elif text.startswith("return"):
                node["return"] = True
            else:
                node["ops"].append(text)

    def value(self, env, expression):
        expression = expression.strip()
        expression = re.sub(r"\br(\d+)\b", r"X[\1]", expression)
        expression = re.sub(r"\bup(\d+)\b", r"up[\1]", expression)
        expression = re.sub(r"\bvararg\[(\d+)\]", r"V[\1-1]", expression)
        expression = re.sub(r"\bT([A-Za-z0-9_]+)\[(\d+)\]", r'Tget("T\1",\2)', expression)
        expression = expression.replace("CompareEq", "==").replace("CompareNe", "!=")
        expression = expression.replace("CompareLe", "<=").replace("CompareGe", ">=")
        expression = expression.replace("CompareLt", "<").replace("CompareGt", ">")
        expression = re.sub(r"\bAdd\b", "+", expression)
        expression = re.sub(r"\bSub\b", "-", expression)
        expression = re.sub(r"\bMul\b", "*", expression)
        expression = re.sub(r"\bDiv\b", "/", expression)
        expression = re.sub(r"\bMod\b", "%", expression)
        expression = re.sub(r"\bNot\s+([A-Za-z0-9_\[\]]+)", r"lua_not(\1)", expression)
        return eval(expression, {"X": env["X"], "up": env["up"], "V": env["V"], "Tget": env["Tget"], "lua_not": lua_not})

    def assign(self, env, target, value):
        match = re.fullmatch(r"r(\d+)", target)
        if match:
            env["X"][int(match.group(1))] = value
            return
        match = re.fullmatch(r"up(\d+)", target)
        if match:
            env["up"][int(match.group(1))] = value
            return
        raise ValueError(f"unsupported assignment {target}")

    def operation(self, env, line):
        call = re.fullmatch(r"(T[A-Za-z0-9_]+)\s*=\s*(r\d+|up\d+)\((.*)\)", line)
        if call:
            name, function, arguments = call.groups()
            env["T"][name] = env["call_results"].get(name)
            env["log"].append(("call", env["mode"], env["pg"], name, env["T"][name]))
            return
        call = re.fullmatch(r"(r\d+|up\d+)\s*=\s*(r\d+|up\d+)\((.*)\)", line)
        if call:
            target, function, arguments = call.groups()
            value = env["call_results"].get(target)
            self.assign(env, target, value)
            env["log"].append(("call", env["mode"], env["pg"], target, value))
            return
        match = re.fullmatch(r"(.+?)\s*=\s*(.+)", line)
        if not match:
            raise ValueError(f"unsupported operation {line}")
        target, expression = match.groups()
        self.assign(env, target, self.value(env, expression))

    def next_node(self, env, node):
        if node["return"] or not node["edges"]:
            return None
        if env["mode"] == 114 and env["pg"] == 250:
            index = self.arrays["K"][env["pg"] - 1]
            return (114, env["X"][index] + 1)
        if node["branch"] is not None:
            condition = lua_truth(self.value(env, node["branch"]))
            if len(node["edges"]) != 2:
                raise ValueError(f"invalid branch edges at {(env['mode'], env['pg'])}")
            return node["edges"][0 if condition else 1]
        if len(node["edges"]) == 1:
            return node["edges"][0]
        raise ValueError(f"unresolved computed dispatch at {(env['mode'], env['pg'])}")

    def run(self, initial, vararg=0, call_results=None):
        env = {
            "X": {index: 0 for index in range(80)},
            "up": {index: 0 for index in range(30)},
            "V": [vararg],
            "T": {},
            "mode": 114,
            "pg": 1,
            "log": [],
            "call_results": call_results or {},
        }
        env["up"][2] = initial
        env["Tget"] = lambda name, index: env["T"].get(name, {}).get(index) if isinstance(env["T"].get(name), dict) else (env["T"].get(name) if index == 1 else None)
        for _ in range(1000):
            key = (env["mode"], env["pg"])
            if key not in self.nodes:
                raise ValueError(f"missing raw node {key}")
            node = self.nodes[key]
            for operation in node["ops"]:
                self.operation(env, operation)
            env["log"].append(("step", key))
            following = self.next_node(env, node)
            if following is None:
                return {
                    "pair": [env["X"][5], env["up"][2]],
                    "return": list(key),
                    "path": [list(item[1]) for item in env["log"] if item[0] == "step"],
                    "log": env["log"],
                }
            env["mode"], env["pg"] = following
        raise ValueError("raw replay did not terminate")


def inverse(value, modulus=MODULUS):
    if math.gcd(value, modulus) != 1:
        raise ValueError(f"non-invertible affine coefficient {value}")
    return pow(value, -1, modulus)


def main():
    raw = Raw5()
    zero = raw.run(0)
    one = raw.run(1)
    if zero["path"] != one["path"] or zero["return"] != [209, 76]:
        raise ValueError("unexpected baseline path")
    first_a = (one["pair"][0] - zero["pair"][0]) % MODULUS
    first_b = zero["pair"][0]
    second_a = (one["pair"][1] - zero["pair"][1]) % MODULUS
    second_b = zero["pair"][1]
    if first_a != raw.arrays["K"][134 - 1] or first_b != raw.arrays["L"][135 - 1]:
        raise ValueError("derived first transform does not match the preserved arrays")

    expected = [
        [112216433, 16508204],
        [180547503, 167496318],
        [122146949, 21864056],
    ]
    first_seed = ((expected[0][0] - first_b) * inverse(first_a)) % MODULUS
    second_seed = ((expected[0][1] - second_b) * inverse(second_a)) % MODULUS
    if first_seed != second_seed:
        raise ValueError("frame pair does not have a common initial state")

    chain = []
    initial = first_seed
    for pair in expected:
        result = raw.run(initial)
        if result["pair"] != pair:
            raise ValueError(f"frame mismatch: {result['pair']} != {pair}")
        chain.append({"initial": initial, "outputs": result["pair"], "return": result["return"], "steps": len(result["path"])})
        initial = result["pair"][1]

    later = raw.run(initial)
    report = {
        "schema": 1,
        "scope": "initial raw-5 affine frame segment only; not a complete table replay or parity claim",
        "lua_semantics": "0 is truthy; nil and false are falsey; temporary call results default to nil",
        "modulus": MODULUS,
        "baseline": {"zero": zero["pair"], "one": one["pair"], "return": zero["return"], "steps": len(zero["path"])},
        "derived_transform": {
            "first": [first_a, first_b],
            "second": [second_a, second_b],
            "form": "output = (coefficient * initial + constant) % 268435456",
        },
        "derived_initial_validation_input": first_seed,
        "chain": chain,
        "next_frame_probe": {"initial": initial, "outputs": later["pair"], "return": later["return"]},
        "unresolved": [
            "actual runtime initialization and call results",
            "later full-width-word producer and Pg=1496 caller overlay",
            "Pg16 byte recurrence and complete 265-byte construction",
        ],
    }
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()

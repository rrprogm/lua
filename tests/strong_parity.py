#!/usr/bin/env python3
"""Verify maximum-settings output with both public deobfuscators.

Every fixture is obfuscated with all protections enabled (including
``anti_devirt``), then checked at three levels:

- the obfuscated program runs under Luau with the original stdout;
- each deobfuscator recovers source instead of comment-only stubs or
  recovery-error markers;
- each deobfuscated program also runs under Luau with the original stdout.

Set LUAU_AST, LUAU_BIN, LARPCORRUPT, and CAOMOD2077 to override tool paths.
"""
import argparse
import concurrent.futures
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

RECOVERY_MARKERS = ("devirt:", "Unsupported:", "WalkIncomplete")


def sh(cmd, cwd=None, timeout=300):
    return subprocess.run(cmd, cwd=cwd, env=os.environ.copy(), capture_output=True, text=True, timeout=timeout)


def comment_only(text):
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return not lines or all(line.startswith("--") for line in lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="*", help="fixture file names; defaults to every tests/cases/*.lua")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--self-host", action=argparse.BooleanOptionalAction, default=True, help="emit with the self-hosted runtime decoder (default: enabled)")
    parser.add_argument("--luraph-outer", action=argparse.BooleanOptionalAction, default=True, help="use the Luraph LPH% outer payload transform (default: enabled)")
    parser.add_argument("--numeric-vm", action="store_true", help="emit numeric L/K/q/o program arrays")
    args = parser.parse_args()

    luau_ast = os.environ.get("LUAU_AST")
    luau = os.environ.get("LUAU_BIN")
    larp = Path(os.environ.get("LARPCORRUPT", "/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator"))
    cao = Path(os.environ.get("CAOMOD2077", "/workspace/github__caomod2077__Deobfuscator-Luraph-V15"))
    if not luau_ast or not luau:
        print("set LUAU_AST and LUAU_BIN", file=sys.stderr)
        return 2

    from obfuscator.compiler import compile_file
    from obfuscator.emitter_v2 import emit_program

    names = args.cases or sorted(path.name for path in (HERE / "cases").glob("*.lua"))

    def check(name):
        case = (HERE / "cases" / name).resolve()
        tmp = Path(tempfile.mkdtemp(prefix="luraph-strong-"))
        obfuscated = tmp / "obfuscated.lua"
        program = compile_file(str(case), luau_ast)
        obfuscated.write_text(
            emit_program(program, anti_devirt=True, self_host=args.self_host, luau_ast=luau_ast, luraph_outer=args.luraph_outer, numeric_vm_enabled=args.numeric_vm),
            encoding="utf-8",
        )

        original = sh([luau, str(case)])
        produced = sh([luau, str(obfuscated)])
        results = {"case": name}
        results["runtime"] = produced.returncode == 0 and produced.stdout == original.stdout and original.returncode == 0
        if not results["runtime"]:
            results["runtime_detail"] = produced.stderr[-300:]

        commands = {
            "larpcorrupt": (
                [sys.executable, str(larp / "Deobfuscator" / "deobf" / "deob.py"), str(obfuscated),
                 "-o", str(tmp / "larp.lua"), "--obfuscator", "luraph_v15"],
                larp / "Deobfuscator" / "deobf",
                tmp / "larp.lua",
            ),
            "caomod2077": (
                ["node", str(cao / "deob.js"), str(obfuscated), "-o", str(tmp / "cao.lua"), "--timeout", "120"],
                cao,
                tmp / "cao.lua",
            ),
        }
        for label, (cmd, cwd, out) in commands.items():
            try:
                result = sh(cmd, cwd=str(cwd))
            except subprocess.TimeoutExpired:
                results[label] = "deobfuscator timeout"
                continue
            if result.returncode != 0 or not out.exists():
                results[label] = "rc=%d, no output: %s" % (result.returncode, (result.stderr or result.stdout)[-200:])
                continue
            text = out.read_text(encoding="utf-8")
            if any(marker in text for marker in RECOVERY_MARKERS):
                results[label] = "recovery error markers"
            elif comment_only(text):
                results[label] = "comment-only stub (%d bytes)" % len(text)
            else:
                try:
                    restored = sh([luau, str(out)], timeout=30)
                except subprocess.TimeoutExpired:
                    results[label] = "deobfuscated program timeout"
                    continue
                results[label] = (
                    "runs-match"
                    if restored.returncode == 0 and restored.stdout == original.stdout
                    else "deobfuscated run mismatch: rc=%d stderr=%s" % (restored.returncode, restored.stderr[-200:])
                )
        return results

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(check, names))

    failures = 0
    for result in results:
        cells = []
        for key in ("runtime", "larpcorrupt", "caomod2077"):
            value = result[key]
            ok = value is True or value == "runs-match"
            failures += 0 if ok else 1
            cells.append("%s=%s" % (key, "PASS" if ok else value))
        print("%s | %s" % (result["case"], " | ".join(cells)))
    print("%d fixture(s), %d failing check(s)" % (len(results), failures))
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())

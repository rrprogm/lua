#!/usr/bin/env python3
"""Obfuscate, execute, and deobfuscate with both public research projects.

Requires the deobfuscator clones and a Luau toolchain. Set LUAU_AST to the
luau-ast binary for source input, or pass --luau-ast. LARPCORRUPT and
CAOMOD2077 select the reference clones; LUAU_BIN can select a luau directory.
"""
import argparse
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

from obfuscator import emitter  # noqa: E402


def sh(cmd, cwd=None, env=None, timeout=300):
    environment = dict(os.environ)
    if env:
        environment.update(env)
    return subprocess.run(cmd, cwd=cwd, env=environment, capture_output=True, text=True, timeout=timeout)


def recovery_error(text):
    return any(marker in text for marker in ("devirt:", "Unsupported:", "WalkIncomplete"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", nargs="?")
    ap.add_argument("--bytecode")
    ap.add_argument("--luau-ast", default=os.environ.get("LUAU_AST"))
    ap.add_argument("--expect", help="required substring in each deobfuscated output")
    ap.add_argument("--loaders", action="store_true", help="also lift loader VMs in larpcorrupt")
    ap.add_argument("--self-host", action=argparse.BooleanOptionalAction, default=True, help="emit with the self-hosted runtime decoder (default: enabled)")
    ap.add_argument("--luraph-outer", action=argparse.BooleanOptionalAction, default=True, help="use the Luraph LPH% outer payload transform (default: enabled)")
    ap.add_argument("--larpcorrupt", default=os.environ.get("LARPCORRUPT", "/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator"))
    ap.add_argument("--caomod2077", default=os.environ.get("CAOMOD2077", "/workspace/github__caomod2077__Deobfuscator-Luraph-V15"))
    args = ap.parse_args()

    source_program = None
    if args.bytecode:
        code = [int(x) for x in args.bytecode.split(",") if x.strip()]
        output = emitter.obfuscate(code)
    elif args.input:
        from obfuscator.compiler import compile_file
        from obfuscator.emitter_v2 import emit_program

        source_program = compile_file(args.input, args.luau_ast)
        output = emit_program(source_program, self_host=args.self_host, luau_ast=args.luau_ast, luraph_outer=args.luraph_outer)
    else:
        ap.error("give an input file or --bytecode")

    tmp = tempfile.mkdtemp(prefix="luraph-roundtrip-")
    obf = os.path.join(tmp, "obfuscated.lua")
    with open(obf, "w", encoding="utf-8") as handle:
        handle.write(output)
    print("[*] obfuscated ->", obf)

    luau = os.environ.get("LUAU_BIN") or os.path.join(args.larpcorrupt, "Deobfuscator", "deobf", "bin")
    luau = os.path.join(luau, "luau") if os.path.isdir(luau) else luau
    ok = True
    original_stdout = None
    if source_program is not None:
        original = sh([luau, args.input])
        original_stdout = original.stdout
        produced = sh([luau, obf])
        print("[*] luau original/obfuscated rc=%d/%d" % (original.returncode, produced.returncode))
        if produced.returncode != 0 or produced.stdout != original_stdout:
            ok = False
            print(produced.stderr[-1000:])
    else:
        produced = sh([luau, obf])
        print("[*] luau run rc=%d %s" % (produced.returncode, produced.stderr.strip()[:200]))
        ok &= produced.returncode == 0

    deob = os.path.join(args.larpcorrupt, "Deobfuscator", "deobf", "deob.py")
    out1 = os.path.join(tmp, "deob-larp.lua")
    env = {"DEVIRT_LOADERS": "1"} if args.loaders else {}
    r = sh([sys.executable, deob, obf, "-o", out1, "--obfuscator", "luraph_v15"], cwd=os.path.dirname(deob), env=env)
    print("[*] larpcorrupt rc=%d" % r.returncode)
    if r.returncode != 0 or not os.path.exists(out1):
        ok = False
    elif recovery_error(open(out1, encoding="utf-8").read()):
        ok = False
        print("larpcorrupt recovery error")
    elif args.expect and args.expect not in open(out1, encoding="utf-8").read():
        ok = False
        print("missing expected text:", args.expect)
    else:
        print(open(out1, encoding="utf-8").read()[:1200])

    deobjs = os.path.join(args.caomod2077, "deob.js")
    out2 = os.path.join(tmp, "deob-caomod.lua")
    r = sh(["node", deobjs, obf, "-o", out2, "--timeout", "120"], cwd=args.caomod2077)
    print("[*] caomod2077 rc=%d" % r.returncode)
    if r.returncode != 0 or not os.path.exists(out2):
        ok = False
    elif recovery_error(open(out2, encoding="utf-8").read()):
        ok = False
        print("caomod2077 recovery error")
    elif args.expect and args.expect not in open(out2, encoding="utf-8").read():
        ok = False
        print("missing expected text:", args.expect)
    else:
        print(open(out2, encoding="utf-8").read()[:1200])

    print("[*] RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

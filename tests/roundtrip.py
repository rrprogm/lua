#!/usr/bin/env python3
"""Round-trip test: obfuscate -> deobfuscate with both public projects -> verify.

Requires the deobfuscator clones and the Luau toolchain:

  LARPCORRUPT   path to luraph-v15-v14.x-deobfuscator clone
  CAOMOD2077    path to Deobfuscator-Luraph-V15 clone
  LUAU_BIN      directory containing the luau binary (optional; defaults to
                LARPCORRUPT/Deobfuscator/deobf/bin)

Usage:
    python3 tests/roundtrip.py --bytecode "1,1,6,1,2,7,5,1,1,2,15,1"
    python3 tests/roundtrip.py program.lua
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
    e = dict(os.environ)
    if env:
        e.update(env)
    r = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True,
                       timeout=timeout)
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input", nargs="?")
    ap.add_argument("--bytecode")
    ap.add_argument("--larpcorrupt",
                    default=os.environ.get("LARPCORRUPT",
                                           "/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator"))
    ap.add_argument("--caomod2077",
                    default=os.environ.get("CAOMOD2077",
                                           "/workspace/github__caomod2077__Deobfuscator-Luraph-V15"))
    args = ap.parse_args()

    if args.bytecode:
        code = [int(x) for x in args.bytecode.split(",") if x.strip()]
    elif args.input:
        from obfuscator.compiler import compile_file
        code = compile_file(args.input)
    else:
        ap.error("give an input file or --bytecode")

    tmp = tempfile.mkdtemp(prefix="luraph-roundtrip-")
    obf = os.path.join(tmp, "obfuscated.lua")
    with open(obf, "w", encoding="utf-8") as f:
        f.write(emitter.obfuscate(code))
    print("[*] obfuscated ->", obf)

    ok = True

    # 1. syntax + runtime check with plain luau
    luau = os.path.join(args.larpcorrupt, "Deobfuscator", "deobf", "bin", "luau")
    r = sh([luau, obf])
    print("[*] luau run rc=%d %s" % (r.returncode, r.stderr.strip()[:200]))
    ok &= r.returncode == 0

    # 2. larpcorrupt devirtualizer
    deob = os.path.join(args.larpcorrupt, "Deobfuscator", "deobf", "deob.py")
    out1 = os.path.join(tmp, "deob-larp.lua")
    r = sh([sys.executable, deob, obf, "-o", out1, "--obfuscator", "luraph_v15"],
           cwd=os.path.dirname(deob), env={"DEVIRT_LOADERS": "1"})
    print("[*] larpcorrupt rc=%d" % r.returncode)
    print(r.stdout[-800:])
    if r.returncode == 0 and os.path.exists(out1):
        print("--- larpcorrupt output ---")
        print(open(out1).read()[:2000])
    else:
        ok = False

    # 3. caomod2077 devirtualizer
    deobjs = os.path.join(args.caomod2077, "deob.js")
    out2 = os.path.join(tmp, "deob-caomod.lua")
    r = sh(["node", deobjs, obf, "-o", out2, "--timeout", "120"],
           cwd=args.caomod2077)
    print("[*] caomod2077 rc=%d" % r.returncode)
    print(r.stdout[-800:])
    if r.returncode == 0 and os.path.exists(out2):
        print("--- caomod2077 output ---")
        print(open(out2).read()[:2000])
    else:
        ok = False

    print("[*] RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

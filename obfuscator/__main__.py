"""CLI: obfuscate Lua source (or raw bytecode) into Luraph v15.2-shaped Luau.

Usage:
    python -m obfuscator input.lua -o output.lua
    python -m obfuscator --bytecode "1,1,6,1,2,7,5,1,1,2,15,1" -o output.lua
"""
import argparse
import sys

from . import emitter


def main(argv=None):
    ap = argparse.ArgumentParser(prog="obfuscator")
    ap.add_argument("input", nargs="?", help="input .lua file")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--bytecode", help="raw instruction array, comma-separated")
    args = ap.parse_args(argv)

    if args.bytecode:
        code = [int(x) for x in args.bytecode.split(",") if x.strip()]
    elif args.input:
        from .compiler import compile_file

        code = compile_file(args.input)
    else:
        ap.error("nothing to obfuscate: give an input file or --bytecode")

    src = emitter.obfuscate(code)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(src)
    print("wrote %s (%d bytes of bytecode)" % (args.output, len(code)))


if __name__ == "__main__":
    main()

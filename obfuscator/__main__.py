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
    ap.add_argument("--luau-ast", help="path to the luau-ast executable")
    ap.add_argument("--no-encrypt", action="store_true", help="emit plaintext prototype tables for debugging")
    ap.add_argument("--no-self-modifying", action="store_true", help="disable self-decoding instruction operands")
    ap.add_argument("--no-lazy-strings", action="store_true", help="store strings directly in the decoded constant pool")
    ap.add_argument("--no-anti-tamper", action="store_true", help="disable payload integrity verification")
    ap.add_argument("--dispatch", choices=("linear", "balanced"), default="balanced")
    ap.add_argument("--no-junk", action="store_true", help="disable unreachable junk dispatch branches")
    ap.add_argument("--no-randomize", action="store_true", help="keep readable generated identifiers")
    ap.add_argument("--anti-devirt", action="store_true", help="enable deobfuscator-compatible anti-devirtualization register prologues")
    ap.add_argument("--self-host", action=argparse.BooleanOptionalAction, default=True, help="compile the payload decoder, verifier and lazy-string decoder into loader VM protos (default: enabled)")
    ap.add_argument("--luraph-outer", action=argparse.BooleanOptionalAction, default=True, help="encode the payload with the verified Luraph LPH% outer transform (default: enabled)")
    ap.add_argument("--numeric-vm", action="store_true", help="store program instructions in numeric L/K/q/o arrays (experimental)")
    ap.add_argument("--reference-vm", action="store_true", help="use the recovered mode-0 reference array codec (experimental subset)")
    ap.add_argument("--luraph-version", default="15.2", help="Luraph header version label (default: 15.2; preserved samples are 15.0)")
    args = ap.parse_args(argv)
    if args.numeric_vm and args.reference_vm:
        ap.error("--numeric-vm and --reference-vm are mutually exclusive")

    if args.bytecode:
        if args.numeric_vm or args.reference_vm:
            ap.error("VM backend options require Lua source input")
        code = [int(x) for x in args.bytecode.split(",") if x.strip()]
        src = emitter.obfuscate(code)
        size = len(code)
    elif args.input:
        from .compiler import compile_file
        from .emitter_v2 import emit_program

        program = compile_file(args.input, args.luau_ast)
        src = emit_program(
            program,
            encrypt=not args.no_encrypt,
            self_modifying=not args.no_self_modifying,
            lazy_strings=not args.no_lazy_strings,
            anti_tamper=not args.no_anti_tamper,
            balanced=args.dispatch == "balanced",
            junk=not args.no_junk,
            randomize=not args.no_randomize,
            anti_devirt=args.anti_devirt,
            self_host=args.self_host,
            luau_ast=args.luau_ast,
            luraph_outer=args.luraph_outer and not args.no_encrypt,
            numeric_vm_enabled=args.numeric_vm,
            reference_vm_enabled=args.reference_vm,
            header_version=args.luraph_version,
        )
        size = len(program.protos[program.root].instructions) * 4
    else:
        ap.error("nothing to obfuscate: give an input file or --bytecode")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(src)
    print("wrote %s (%d bytecode slots)" % (args.output, size))


if __name__ == "__main__":
    main()

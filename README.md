# lua

Clean-room Python research implementation of a Luraph v15.2-shaped Lua/Luau
obfuscator, developed against the public deobfuscation projects:

- [caomod2077/Deobfuscator-Luraph-V15](https://github.com/caomod2077/Deobfuscator-Luraph-V15)
- [larpcorrupt/luraph-v15-v14.x-deobfuscator](https://github.com/larpcorrupt/luraph-v15-v14.x-deobfuscator)

## Implemented

- Luau AST frontend using the official `luau-ast` JSON executable.
- Fixed-width, four-slot register VM with arithmetic, tables, calls,
  multi-return values, varargs, branches, numeric/generic loops, methods, and
  non-capturing nested prototypes.
- A separate loader VM and a shared program VM using the closure-maker and
  self-indexed proto patterns expected by the deobfuscators.
- Versioned binary prototype serialization inside an encrypted `LPH:` payload.
- Lazy per-string decryption through a metatable `__index` decoder and caching.
- Self-modifying `LOADK` operands with in-place decode and re-dispatch.
- Payload checksum verification and numeric LCG trap factories.
- Linear or balanced opcode dispatch, unreachable junk branches, and
  identifier randomization that preserves strings and comments.
- Legacy raw-bytecode emission remains available through `--bytecode`.

## Usage

Build or locate Luau 0.739+ and set `LUAU_AST` to its `luau-ast` binary:

```bash
export LUAU_AST=/path/to/luau-ast
python3 -m obfuscator input.lua -o output.lua
```

Useful compatibility/debug switches:

```bash
python3 -m obfuscator input.lua -o output.lua --dispatch linear
python3 -m obfuscator input.lua -o output.lua --no-encrypt
python3 -m obfuscator input.lua -o output.lua --no-randomize
python3 -m obfuscator --bytecode "1,1,6,1,2,7,5,1,1,2,15,1" -o output.lua
```

## Verification

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tests/roundtrip.py program.lua --expect 'return 42'
```

`tests/roundtrip.py` executes the original and obfuscated programs, then runs
both public deobfuscators. `LARPCORRUPT`, `CAOMOD2077`, `LUAU_BIN`, and
`LUAU_AST` can override the default tool locations. Add `--loaders` to lift
loader VMs in larpcorrupt as well.

## Current limitations

This is not yet a claim of complete Luraph v15.2 feature parity. Dynamic
captured variables and recursive local-function captures require a frame-box
backend and are rejected at compile time rather than emitted incorrectly.
Stable constant captures are folded. Mixed fixed/vararg return lists are also
rejected explicitly. The instruction set uses fixed-width slots and a custom
payload format rather than copying Luraph's proprietary 128-bias encoding.

See `docs/v15-architecture.md` for the sample/deobfuscator compatibility
notes.

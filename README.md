# lua

Clean-room Python research implementation of a Luraph v15.2-shaped Lua/Luau
obfuscator, developed against the public deobfuscation projects:

- [caomod2077/Deobfuscator-Luraph-V15](https://github.com/caomod2077/Deobfuscator-Luraph-V15)
- [larpcorrupt/luraph-v15-v14.x-deobfuscator](https://github.com/larpcorrupt/luraph-v15-v14.x-deobfuscator)

## Implemented

- Luau AST frontend using the official `luau-ast` JSON executable.
- Fixed-width, four-slot register VM with arithmetic (including floor
  division), shaped tables, dynamic calls, multi-return values, varargs,
  branches, methods, nested prototypes, and recursive local functions.
- Grouped and type-asserted expressions, interpolated strings, and type-only
  declarations.
- Mixed fixed/vararg/call return lists and dynamic call/table arguments with
  correct Lua truncation, trailing multi-value expansion, and nil preservation.
- Numeric, generic, while, and repeat loops with `continue`, repeat-condition
  scope, and per-iteration bindings for loop variables and loop-local
  declarations.
- Dynamic open-box captures, including independent captures created in loop
  bodies.
- A separate loader VM, a v15.2 two-level program maker, and an equivalent
  one-level compatibility maker for larpcorrupt.
- Versioned binary prototype serialization inside an encrypted `LPH:` payload.
- Lazy per-string decryption through a metatable `__index` decoder and caching.
- Self-modifying `LOADK` operands with in-place decode and re-dispatch.
- Payload checksum verification and numeric LCG trap factories.
- Linear or balanced opcode dispatch, unreachable junk branches, and
  identifier randomization that preserves strings and comments.
- Optional `--anti-devirt` prototype guards in both program VM makers plus a
  harness-only `LPH_CRASH` branch. In ordinary Luau the branch is inert; in
  the public deobfuscation harness it stops recovery. This is not a claim of
  universal deobfuscation resistance.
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
python3 -m obfuscator input.lua -o output.lua --anti-devirt
python3 -m obfuscator --bytecode "1,1,6,1,2,7,5,1,1,2,15,1" -o output.lua
```

## Strong-protection mode

`--anti-devirt` adds a transient root-prototype value to register 1 and
clears it before dispatch in both program VM makers. The loader is unchanged.
It also adds an entry check for the public harness's `__PID` global: ordinary
Luau has no such global and continues normally, while the research harness
raises `LPH_CRASH` before recording program behavior. This interrupts the
public devirtualizers; it does not make the output immune to static analysis
or other deobfuscators. The default mode remains the compatibility mode used
by the round-trip and regression tests.

## Verification

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tests/roundtrip.py program.lua --expect 'return 42'
python3 tests/regression.py
```

`tests/roundtrip.py` executes the original and obfuscated programs, then runs
both public deobfuscators. `tests/regression.py` runs every fixture in
`tests/cases/` through the same round trip and rejects deobfuscator recovery
errors. `LARPCORRUPT`,
`CAOMOD2077`, `LUAU_BIN`, and `LUAU_AST` can override the default tool
locations. Add `--loaders` to lift loader VMs in larpcorrupt as well.

## Format compatibility

Dynamic captures use shared open boxes (`{[7]=registers,[6]=index}`), so
writes through parent and child closures remain visible. Recursive local
functions capture their own register box. The emitter includes the v15.2
`method → factory → VM closure` shape; caomod2077 normalizes it, while the
`[2002]` one-level alias lets larpcorrupt consume the same output directly.
Loop variables and locals declared in loop bodies receive fresh boxes on each
iteration, preserving independent closures without changing loop control.
Global reads and writes use the environment table so source names cannot be
shadowed by generated VM locals.

The instruction set uses fixed-width slots and a custom payload format rather
than copying Luraph's proprietary 128-bias encoding. This is a clean-room
compatibility implementation, not a byte-for-byte copy of the proprietary
format.

See `docs/v15-architecture.md` for the sample/deobfuscator compatibility
notes.

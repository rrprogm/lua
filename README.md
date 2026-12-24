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
- Versioned binary prototype serialization inside an encrypted `LPH:` payload,
  wrapped in the verified Luraph `LPH%` outer base-85-style transform by default,
  with optional reversible per-byte substitution framing for reference samples.
- Metadata-only reference corpus manifest with original/recovered sizes, hashes,
  and explicit v15.0 version labels; see `docs/reference-corpus.md`.
- Experimental `--numeric-vm` output with parallel numeric `L/K/q/o` instruction
  arrays, one PC slot per instruction, numeric payload round trips, and the same
  runtime semantics as the fixed-width backend.
- Experimental `--reference-vm` output for the recovered mode-0 subset: exact
  `B/M/X/h` array encoding, self-decoding vararg and buffer-slot handlers, and
  the observed global-load, constant-call, no-op, and return operations.
- Lazy per-string decryption through a metatable `__index` decoder and caching.
- Self-modifying `LOADK` operands with in-place decode and re-dispatch.
- Self-hosted runtime support: the outer and payload decoders, checksum
  verifier, trap, and lazy-string decoder are compiled into loader VM protos, so the
  plaintext output no longer contains the stream cipher, checksum, payload
  parser, or lazy decoder as readable Lua. `--no-self-host` restores the
  previous plaintext decoder for debugging.
- Correct if/elseif/else chains and unconditional box-key initialization for
  loop variables and loop-local declarations.
- Linear or balanced opcode dispatch, unreachable junk branches, and
  identifier randomization that preserves strings and comments.
- Optional `--anti-devirt` register prologue guards in both program VM
  makers. Maximum-settings output is still fully recovered by both public
  deobfuscators; `tests/strong_parity.py` checks that every fixture's
  deobfuscated program runs with the original stdout.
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
python3 -m obfuscator input.lua -o output.lua --no-self-host
python3 -m obfuscator input.lua -o output.lua --no-luraph-outer
python3 -m obfuscator input.lua -o output.lua --numeric-vm
python3 -m obfuscator input.lua -o output.lua --reference-vm
python3 -m obfuscator input.lua -o output.lua --luraph-version 15.0
python3 -m obfuscator --bytecode "1,1,6,1,2,7,5,1,1,2,15,1" -o output.lua
```

## Strong-protection mode

All protections can be enabled together: encrypted payload, self-modifying
instructions, lazy strings, checksum verification with its trap factory,
balanced dispatch, junk branches, identifier randomization, the self-hosted
runtime decoder (default), and `--anti-devirt`. The last option adds a
transient root-prototype value to
register 1 and clears it before dispatch in both program VM makers; the
loader is unchanged. It deliberately emits no harness-specific crash
branches, so maximum-settings output stays deobfuscator-compatible instead of
merely breaking the research tools. `tests/strong_parity.py` verifies that
property for every fixture.

## Verification

```bash
python3 -m unittest discover -s tests -p 'test_*.py' -v
python3 tests/roundtrip.py program.lua --expect 'return 42'
python3 tests/regression.py
python3 tests/strong_parity.py
```

`tests/roundtrip.py` executes the original and obfuscated programs, then runs
both public deobfuscators. `tests/regression.py` runs every fixture in
`tests/cases/` through the same round trip and rejects deobfuscator recovery
errors. `tests/strong_parity.py` repeats that matrix with every protection
enabled and additionally executes each deobfuscated program, requiring the
original stdout from the obfuscated and the restored code alike. Both
scripts default to the self-hosted runtime; pass `--no-self-host` to check
the legacy plaintext decoder path as well. Pass `--numeric-vm` to
`tests/strong_parity.py` to run the same matrix against numeric-array output.
`LARPCORRUPT`, `CAOMOD2077`,
`LUAU_BIN`, and `LUAU_AST` can override the default tool locations. Add
`--loaders` to `tests/roundtrip.py` to lift loader VMs in larpcorrupt as
well.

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

The default outer payload uses the verified Luraph `LPH%` marker and five-byte
base-85-style transform, including the captured digit ordering and little-endian
32-bit output words. The outer codec also supports reversible per-byte
substitution framing; both preserved speed and Blox raw payloads round-trip
exactly at this layer. The inner instruction set and payload serialization still
use fixed-width slots and a custom format rather than copying Luraph's
proprietary 128-bias encoding. This is not yet a byte-for-byte copy of the
complete proprietary format; `--no-luraph-outer` retains the previous outer
representation for compatibility testing. `--numeric-vm` changes the program
instruction storage to parallel numeric arrays, but its opcode assignments and
payload serialization remain clean-room formats; it is not a byte-for-byte copy
of Luraph's complete proprietary format. `--reference-vm` implements only the
recovered mode-0 hello subset and its self-decode transforms; it does not yet
cover the other VM modes, archive metadata, payload serialization, or complete
byte-for-byte output.

See `docs/v15-architecture.md` for the sample/deobfuscator compatibility
notes.

# lua

Research project: a Python implementation of a Luraph v15.2-compatible Lua obfuscator,
developed against public Luraph deobfuscation research.

## Goals

- Reproduce the Luraph v15.2 obfuscation architecture for Lua/Luau:
  - `return setmetatable({...})` VM object with numeric-keyed global table
  - Obfuscated handler functions and flattened if-tree dispatcher loops
  - Register-based VM with biased-varint (128-bias) operand encoding
  - Encrypted payload blobs (`LPH:` string family) and lazy constant decryption
  - Anti-tamper traps and closure-maker VM entry patterns
- Achieve round-trip compatibility: output must be devirtualizable by the public
  deobfuscators:
  - [caomod2077/Deobfuscator-Luraph-V15](https://github.com/caomod2077/Deobfuscator-Luraph-V15)
  - [larpcorrupt/luraph-v15-v14.x-deobfuscator](https://github.com/larpcorrupt/luraph-v15-v14.x-deobfuscator)
- Validate with the regression samples from those projects (e.g.
  `001_vm_like_dispatch`).

## Status

Early stage: environment setup, sample analysis, and format documentation.
See `docs/` for reverse-engineering notes on the v15.2 file structure.

## Layout

- `obfuscator/` — Python implementation (parser, VM compiler, Luau emitter)
- `docs/` — format analysis and research notes
- `tests/` — round-trip tests against deobfuscator output

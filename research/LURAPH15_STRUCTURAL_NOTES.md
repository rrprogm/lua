# Luraph v15.0 structural evidence

## Scope

This bundle records a structural comparison against the preserved
`001_vm_like_dispatch-obfuscated.lua` reference sample. Its header identifies
**Luraph Obfuscator v15.0**, and its documentation describes a pure-math
stack-VM regression sample. It is **not** Speed or Luraph v15.2 ground truth.
The original sample and executable harness are not included in PR #3.

The evidence was extracted statically from Luau AST source spans; no Lua code
was executed. `artifacts/luraph15_structural_evidence.json` contains only the
selected fields and their hashes.

## New observations

1. The sample's `JW` helper is exactly `value % 4294967296`. Its `OW` helper
   performs 32-bit multiplication using 16-bit limbs. The Speed payload contains
   analogous `P:Vs`/`P:Cs` anti-tamper arithmetic. This clarifies the arithmetic
   shape, but does **not** prove the Speed helper identities.
2. Numeric field `115` is a closure state machine that repeatedly updates
   `K[1][5][K[1][4]]` using `(A * state + B) % 268435456`. This is structurally
   related to the Speed `raw_5` nested-cell affine path. The constants and
   control flow are sample-specific and must not be transferred.
3. Numeric field `100` is a buffer-based RC4-like loop with nested frame cells
   and separate read/write phases. It is a lead for the unresolved `Pg1261`
   output-pass analysis, not a recovered Speed algorithm.
4. Named field `G` contains nine numeric constants. Its role is unresolved; it
   is not being used as Speed evidence.

## Baseline and next work

Before this bundle was added, the portable checks passed:

- `verify_research.py`: `OK 1382 checks; 5,934 buffers and 1,218 block solutions verified`
- `verify_keygen.py`: `OK 44 key-generation checks`

Continue with the Speed-specific `Pg=1496` overlay and the PC `506` producer.
The final `Pg16` writer is separately replayed in `artifacts/pg16_replay.json`;
its upstream byte producer and run initialization remain open. Do not claim
byte-for-byte parity from this structural comparison.

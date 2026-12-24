# Luraph v15.x obfuscation architecture — reverse-engineering notes

Notes derived from three Luraph **v15.2** samples and the public deobfuscation
projects:

- `caomod2077/Deobfuscator-Luraph-V15`
- `larpcorrupt/luraph-v15-v14.x-deobfuscator` (plugin `luraph_v15`)

All sample files share the same envelope:

```lua
-- This file was protected using Luraph Obfuscator v15.2 [https://lura.ph/]

return setmetatable({ ...huge table... }, {}):ENTRY()(...);
```

## 1. File envelope

- Header comment identifies the protector and version (`v15.0` … `v15.2`).
- The whole program is one `return setmetatable(T, {})` where `T` is a table with
  thousands of fields; the empty metatable `{}` is then indexed with `:ENTRY()`
  and called with the chunk's varargs `(...)`.
- `T` is both the **VM object** (handlers and helpers are fields of `T`, accessed
  as `K:Method(...)` / `K[n](...)` inside the VM) and the **global table**
  (numeric keys `[n] = <global>` hardcode script globals, see below).

### Numeric global table

Fields like `[111] = buffer.readu8`, `[104] = bit32.bxor`, `[59] = string.gmatch`,
`[18] = Vector3.new`, `[2] = pcall`, `[116] = getfenv`. Inside handlers, globals
are reached through the VM object: `M[111](buf, off)` = `buffer.readu8(buf, off)`.
This is Luraph's "Hardcode Globals" technique: it hides which globals the script
uses and makes the VM object double as the environment.

### Named fields

- Obfuscated handler functions (`eT`, `NO`, `dO`, `XO`, …) — the loader VM's
  opcode handlers (section 3).
- String/constant fields: `Wl = "LPH:"`, `IW = "n"`, `Pl = true`, `AW = false`.
- One long-string payload field, e.g. `mO = [==[LPH:…]==]` — the encrypted
  payload blob (section 5).
- Anti-tamper closures under numeric keys: `[115] = function(K,K,K,K) return
  function() … end end` — LCG-based crash traps
  (`x = (a*x + c) % 268435456` chains that corrupt VM state and error out).

## 2. Two VM layers

Luraph v15 output contains **two virtual machines**:

### 2a. Loader VM (outer, flattened state machine)

- Dispatcher functions shaped like:
  ```lua
  X = function(K, J, r)
    local B = {[2] = J}
    local l, j, d, … = K:x(B)      -- VM-object method fetches initial state
    …
    while l do
      if V <= 163 then
        if V <= 81 then …
          V, h, J, … = K:A(B, u, e, H, o, V, O, s, h, L)  -- call handler method
          continue
        …
      end
    end
  ```
- Every handler is a separate function field returning
  `next_state, …new_register_values`. The dispatcher is a flattened if-tree on
  the state variable; each branch tail-calls the next handler and `continue`s.
- The loader decrypts the payload blob, rebuilds the real program, and starts
  the inner VM. The deobfuscator normally **skips** this layer
  (`DEVIRT_LOADERS=1` lifts it too, as `vm_root_<pid>`).

### 2b. Inner VM (the real program)

A register-based bytecode VM built by **closure makers**. Structure (from the
fully-liftable regression sample `001_vm_like_dispatch-obfuscated.lua`):

```lua
[29] = function(K, J, J, r, B)        -- closure MAKER (state machine)
  local B, l, j
  local d, Y, N, … = K[34], K[23], …  -- helper bindings from the VM object
  while true do
    if o <= 0 then return E           -- o = 0: done
    elseif o <= 1 then
      B = J[J[11]]; l = J[J[6]]; j = J[J[8]]   -- proto, self-indexed: J[J[k]]
      o, E, … = 2, 13, …
    else
      …
      o, E = 0, function(...)         -- VM closure, created by assignment
        local y, g, … = s, d(e), …
        local d, N, … = Y(function(...)   -- inner maker Y builds the real closure
          local Y, z, S, …
          if F == 74 then             -- mode-selected dispatch loops
            while true do
              local P = j[y]          -- opcode = code[pc]
              if P >= 12 then …       -- if-tree of inline handlers
                …
              end
              y += 1                  -- advance pc
            end
          end
          if F == 178 then … end      -- another mode
          …
        end)
        …
      end
    end
  end
end
```

Inner-VM conventions observed:

- ** registers**: register file `g`, frame/upvalue table `r`; frames are proxy
  objects read/written through `Y[5][Y[4]]`.
- **Instruction arrays**: `j` (opcodes) plus parallel operand arrays `B`, `D`,
  `W`; program counter `y`. Handlers advance with `y += 1` (or more for
  multi-word instructions), jump with `y = …`, and leave the loop with `break`.
- **Operand encoding**: 128-biased varints. A value is split into 7-bit groups
  with a bias of 128 per byte; the byte count is derived from magnitude
  (`z = _ < 16384 and 7 or (_ < 2097152 and 14 or 21)`), then decoded through
  VM-object helpers (`K:JW`, `K:OW`, …). Some handlers are **self-modifying**:
  they rewrite operand bytes in place (`D[y] = K:JW(…)`) and re-dispatch
  (`y -= 1`), which is how lazy constants are decrypted at run time.
- **Modes**: the inner closure contains several dispatch loops selected by a
  mode value (`if F == 74 then … if F == 178 then …`); different modes use
  different handler sets.

## 3. Loader handler convention (v15.2 samples)

From the uploaded v15.2 samples, loader handlers look like:

```lua
dO = function(M, m, K, _, D, Q, f, U, V, t, j, h)
  if K <= 186 then
    if K <= 185 then
      local z = M[111](t, 2 + V)          -- M[111] = buffer.readu8
      if z >= 128 then return 76, Q, h, t, z
      else return 23, Q, h, z, m end
    else … end
  elseif K <= 187 then …
  else
    local K = (j + m * Q) % 256
    M[120](_, D, (M[104](K, h, (M[111](t, D + U)))))  -- bxor / writeu8
    return 162, K, h, t, m
  end
end
```

- First return value = next state; remaining values = new register contents.
- `M[n]` numeric indexing reaches the hardcoded globals.
- The 128-bias decoding idiom recurs everywhere:
  `local z = M[111](t, 2+V); if z >= 128 then …` (multi-byte varint continue
  bit), and dword assembly
  `128*(a-128) + 16384*(b-128) + 2097152*(c-128) + …`.

## 4. Payload blob

- One field holds a long string starting with `LPH:` followed by a huge
  encoded blob (hundreds of KB). It is decrypted at run time by loader handlers
  (XOR chains via `bit32.bxor`, buffer reads/writes) into the inner VM's
  instruction arrays.
- v15.2 samples also contain lazy string-decryption tables with `__index`
  metamethods (`LPH_ENCSTR`-style): constants are decoded on first access.

## 5. Anti-tamper

- Numeric-keyed closure factories (`[n] = function(K,K,K,K) return function()
  … end end`) install LCG state machines
  (`x = (a*x + c) % 268435456`) that detect tampering and crash the VM
  (`LPH_CRASH()`-style traps; license/hook checks).
- The deobfuscator attributes traps (`\0TRIGGER n`) and re-runs with the
  guilty proto skipped; a trapped run whose skip *reduces* recorded statements
  is kept (license checks).

## 6. What the deobfuscators require (compatibility contract)

From `larpcorrupt/.../obfuscators/luraph_v15/vmmap.py` and `devirt.py`:

1. **Detection**: header `Luraph Obfuscator v15` or the
   `return setmetatable({[n]=bit32.x, …` VM-object shape.
2. **Dispatch loops** must match `while true do local op = ARR[PC]; <if-tree>`
   (`AstStatWhile` with constant-true condition; first body statement assigns
   `ARR[PC]`; second is an `if`). The if-tree is resolved per opcode value with
   comparisons against the opcode local.
3. **Closure makers**: a function with ≥ 2 parameters whose second-visible
   parameter (the *proto*) is indexed through itself (`P[P[k]]`). In the
   v15.2 shape, an outer method returns a factory and the factory returns the
   vararg VM closure; caomod2077's `normalize152` converts that to the
   one-level assignment form (`S, h = n, function(…) … end`). The emitter
   also carries a `[2002]` one-level alias so larpcorrupt can consume the same
   file directly. Entry hooks capture maker locals and proto data at run time.
4. **Lifting**: `luasym.Interp` symbolically executes one iteration of the real
   dispatch loop per instruction, with operand arrays/helpers concrete (from
   the runtime dump) and registers symbolic. Handler bodies must therefore use
   Lua constructs the symbolic interpreter supports. Instruction decoders
   (self-modifying handlers) simply run and the instruction is dispatched
   again.
5. **Runtime**: the file must execute in the sandboxed Luau runtime
   (`envlog.luau` + Roblox API emulation: `buffer.*`, `bit32.*`, `Vector3`,
   `Rect`, `UDim2`, …). The vector metatable must stay writable (patched
   `luau` build, see `bin/build_luau.py`).

## 7. Validation environment (this repo's tooling)

- Luau 0.739 built from source with the `lveclib.cpp` vector-metatable patch
  (see `larpcorrupt …/deobf/bin/build_luau.py`); produces `luau`, `luau-ast`,
  `luau-analyze`, `luau-compile`.
- Round-trip reference: `001_vm_like_dispatch-obfuscated.lua` →
  `DEVIRT_LOADERS=1 python3 deob.py … --obfuscator luraph_v15` recovers the
  original stack-machine source as `vm_root_27` (7 functions, 0 unlifted
  blocks).
- The uploaded v15.2 samples only partially deobfuscate out of the box: the
  caomod2077 pipeline reports `normalize152: rewrote 1 v15.2 closure maker(s)`
  but the run aborts (`endless loop in the script's own code`) after anti-tamper
  traps; output is a stub. Reproducing the *structure* without the hostile
  anti-tamper should yield strictly better liftability — that is the goal of
  this project.

## 8. Clean-room implementation status

The repository includes a source compiler and emitter implementing the
compatibility contract above with a fixed-width instruction array, a separate
loader VM, encrypted payload reconstruction, lazy string pools, self-modifying
constant operands, integrity traps, balanced/linear dispatch, and randomized
identifiers. The legacy raw-bytecode emitter is preserved for regression tests.

Captured variables use per-register open boxes (`{[7]=registers,[6]=index}`)
and the `box[7][box[6]]` access idiom. Closure sites pass either a new box for
an immediate parent register or an existing box through the parent capture
list. Loop variables and locals declared in loop bodies receive fresh boxes on
each iteration, preserving independent closures and recursive loop functions
without changing the internal loop control registers.

Return and call lowering supports fixed values mixed with varargs and calls. A
non-trailing expression is truncated to one value; a trailing vararg or call
expands through packed handlers so fixed values and nils are retained. Table
constructors use explicit array positions and shaped allocator factories to
preserve Luau's field ordering and sparse-table behavior. Grouped and
type-asserted expressions force one value, while interpolated strings use a
maker-captured `tostring` conversion.

The emitter contains the v15.2 `method → factory → VM closure` maker and a
`[2002]` one-level compatibility maker. caomod2077 rewrites the former with
`normalize152`; larpcorrupt uses the latter directly. Proto field `[9]` selects
the normalized maker when `K.__MK0` exists and the compatibility maker
otherwise.

Verified locally with Luau and both public deobfuscators: constants and strings,
arithmetic including floor division, shaped and multi-value tables, dynamic
calls and fixed/vararg/call return lists, grouped/asserted/interpolated
expressions, type-only declarations, dynamic and recursive captures, nested
captures, shared mutations, independent closure invocations, conditionals,
numeric/generic/while/repeat loops with `continue`, per-iteration loop bindings,
method definitions, and global-name collisions. `tests/cases/` contains
permanent fixtures and `tests/regression.py` runs them through both
deobfuscators while rejecting recovery-error stubs. An unexecuted lazy-string
branch also completes a constant-request round.

The default outer payload implements the verified `LPH%` five-byte base-85-style
transform and its loader decoder. The optional substitution layer reversibly
reproduces the preserved speed and Blox raw `LPH%` payloads and their distinct
outer decoder parameters. The inner payload format and instruction encoding
remain clean-room designs, not a byte-for-byte copy of Luraph's proprietary
128-bias format. `docs/reference-corpus.md` records the metadata-only sample
inventory; its original samples declare v15.0, not v15.2. `--no-luraph-outer` selects the previous outer
representation. The experimental `--numeric-vm` backend stores instructions in
parallel `L/K/q/o` arrays with one PC slot per instruction and supports numeric
payload round trips; its opcode assignments and serialization are still
clean-room formats rather than byte-identical Luraph output. The experimental
`--reference-vm` backend implements the recovered mode-0 hello subset, including
its exact initial `B/M/X/h` arrays and self-decode transforms. It is not yet a
complete VM-mode, archive, payload, or byte-for-byte implementation.

The optional `anti_devirt` emitter mode adds a transient root-prototype value
to register 1 and clears it before dispatch in both program VM makers. It is
not added to the loader, and it emits no harness-specific crash branches:
maximum-settings output is expected to remain recoverable by both public
deobfuscators. `tests/strong_parity.py` checks that full matrix — all 21
fixtures pass Luau runtime equivalence, and both deobfuscators restore
programs that run with the original stdout. An earlier version of this mode
also raised `LPH_CRASH` when the harness `__PID` global was present; that
branch was removed because deliberately breaking the research deobfuscators
is outside the project's compatibility target. Thirty-five strong-mode option
variants also passed runtime equivalence.

## Self-hosted runtime decoder

The outer and payload decoders, checksum verifier, trap, and lazy-string
decoder are written as Luau source in `obfuscator/runtime.py`, compiled with
the same frontend as user programs, and emitted as plain proto data at keys
`[1500]` (bootstrap), `[1501]` (root loader), `[1502]` (lazy strings), and
`[1503]` (outer decoder when enabled). The loader maker `[2001]` executes
those protos; its dispatch is generated over the combined loader instruction
set, with loader table shapes at `[6000+shape]`. The entry function creates
the bootstrap and optional outer closures, decodes the payload, assigns
program makers, and starts the root loader.
The stream cipher, checksum, payload parser, and lazy decoder therefore no
longer appear as readable plaintext Lua. `--no-self-host` restores the
previous plaintext `[3000]`–`[3003]` decoder functions.

Two compiler bugs were fixed while bringing this up:

- luau-ast represents `elseif` as an `AstStatIf` in `elsebody`; the compiler
  previously passed it to `compile_block`, which emitted nothing and silently
  dropped every elseif chain. `compile_if` now compiles nested `AstStatIf`
  else-bodies recursively.
- Box key constants (1, 6, 7) were cached at their first use site, which could
  be inside a skipped branch and leave later box operations with nil keys.
  They are now initialized unconditionally at function entry.

Fixtures `tests/cases/elseif_chain.lua` and `tests/cases/box_key_scope.lua`
cover both regressions.

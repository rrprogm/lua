# Research scripts

`active/` contains scripts retained as research provenance and possible starting
points. `rejected/` contains experiments that were superseded, failed, or based
on an incorrect assumption. A file being present does not mean its conclusion is
valid; read [../REJECTED_APPROACHES.md](../REJECTED_APPROACHES.md) first.

Most original scripts expect the scratch layout `/tmp/luraph-work` and may refer
to these external clones:

```text
/workspace/github__caomod2077__Deobfuscator-Luraph-V15
/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator
```

They are not self-contained regression tests. `active/run_table_trace_capture.py`
is preserved as capture provenance, but it requires the original scratch Luau
runtime, sample, and harness layout; do not run it expecting a portable result.
In particular, do not run the rejected archive parser as a source of truth: its
little-endian varint decoding was wrong. Use `active/parse_archive_headers.py`
and `artifacts/archive_headers_corrected.txt` instead.

`replay_frame_chain.py` is a self-contained offline raw-IR check for the
initial affine frame chain. It uses Luau truthiness and derives its validation
input from the preserved frame pairs; it is not a complete key-generation
replay or a parity claim. `replay_recursive_counter.py` and
`verify_recursive_counter.py` add a bounded recursive-counter consistency model:
it derives the initial state by modular inversion, checks raw affine transitions
and terminal paths, matches the exact counter hash and frame chain, and reproduces
the first serialized word. It does not independently identify `up3`, recover
later producers, or establish parity.

`replay_guest_vm.py` checks the same initial chain with explicit mode-114
handler operations and records the next-frame probe. Its nested R cell and
helper-call scope are documented in the script; it is not a complete table
replay. `audit_guest_modes.py` audits the preserved mode-52 self-modifying XOR
overlay and standalone mode-52/mode-209 affine blocks against `raw_5.txt` and
the extracted dispatcher. `verify_guest_modes.py` regenerates the audit
byte-for-byte and checks every standalone formula and CFG path; terminal caller
propagation remains unresolved because the raw-5 helper values are not modeled.
`replay_raw29.py` replays the raw-29 reduced buffer transform against the known
2,087-byte record, 389 archive records, and 2,076 additional preserved solution
replays. `verify_raw29.py` checks all 2,467 replays and the reduced parameter
mapping without claiming original K/y recovery. `replay_raw18.py` replays four preserved raw-18 CFG inputs and checks
the simplified hash formula without claiming a connection to the key table.
`analyze_pc506_caller.py` extracts the static PC-506 caller dataflow from the
preserved annotations and call-stack registers, including the `R13=1496`
lookups and the `R18(R19,R20)` call at PC `7888`. `verify_pc506_caller.py`
regenerates its artifact byte-for-byte and checks the SETLIST/table corroboration;
it does not recover the runtime upvalue/table contents or prove a universal
saved-PC mapping. `analyze_pc1780_handoff.py` extracts the pointer-free PC `1772..1783`
nested-box handoff and mode-209 opcode-22 caller from the preserved annotations,
source frame, live arrays, and call stack. Its verifier checks the exact
`f[5][129]=21864056` write and operand-order cross-check without recovering
runtime table identities. `extract_upvalue_map.py` and `verify_upvalue_map.py` extract and
check the pointer-free names of all 32 upvalue slots and the local register slots,
including `U7=L`, `U8=K`, `U31=O`, and `R11=X`; they do not infer values at index
`1496`. `extract_setlist_stream.py` recreates the pointer-free PC-506 stream report and
validates the recovered word and byte sequences. `replay_pg16.py` replays the
preserved `raw_11` writer against all 108 singleton byte events in the three
recovered runs; it validates the final writer operation, not the upstream byte
producer or a complete table replay. `replay_serializer.py` replays all 147
PC-506 events through the preserved Pg23/raw-9 and Pg16/raw-11 writer CFGs,
validating serialization of entries `1..264`; it does not identify the
input-value producer or establish parity. `analyze_setlist_counter.py`
extracts the exact `1..19998` singleton-counter run from the preserved SETLIST
trace, checks its relationship to the raw-5 terminal comparisons, and records
negative raw-18 probes for simple encodings of that run. It does not prove the
`up3` target or self-recursion. `analyze_archive_records.py` recomputes the
392-run archive map from the preserved source and block summary, marks the three
ambiguous two-byte runs, and extracts the 281 complete first-occurrence
permutations for records with plaintext marker `81 0a 29` at bytes `8..10`.
It also checks the exact `0x3f`/`0xb8` partition and the aligned first-`0x84`
boundaries, including the independent 193-group `ur` reference. It does not
claim a complete archive decoder, stock instruction layout, or prototype layout.
`analyze_exact_buffers.py` verifies the 282 marker-bearing preserved buffers,
including the 281 archive-map SHA-256 matches and independent buffer 622. It
checks the count-prefixed word region, unique tail candidate, four-byte
intermediate alignment, and diagnostic rank normalization. It does not decode
record bodies or establish prototype semantics; `verify_exact_buffers.py`
regenerates and checks the complete report.

`recover_nonwrite_entries.py` finds unique canonical header chains in the
remaining gaps and applies the reduced `(c0, K XOR y)` transform solver to
preserved buffers, reference literals, and binary-record invariants. It recovers
47 of 50 entries, including 46 reference-corroborated strings and one binary
plaintext, but leaves three short blocks unresolved and does not recover
original encoder parameters. `recover_contiguous_chains.py` extends the search
to unambiguous contiguous header chains, preserving 220 chains and 593 distinct
reference-corroborated plaintexts with zero overlaps. It does not claim a
complete archive decoder. `recover_expanded_strings.py` extends the offline
search to all canonical headers in the remaining intervals, accepting only one
printable plaintext with exact transform replay and independent
reference/buffer corroboration. It preserves 345 new strings, six ambiguous
candidates, and the separately verified 2,087-byte binary record; it does not
recover original encoder parameters or claim a complete archive decoder.

For a portable check of the preserved evidence, run from the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_research.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_keygen.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_nonwrite.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_contiguous.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_expanded_strings.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_exact_buffers.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_guest_modes.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_pc506_caller.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_upvalue_map.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_recursive_counter.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_frame_chain.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_recursive_counter.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_guest_vm.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/audit_guest_modes.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/analyze_pc506_caller.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/analyze_pc1780_handoff.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_raw18.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/extract_setlist_stream.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/analyze_setlist_counter.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/analyze_archive_records.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/analyze_exact_buffers.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/recover_nonwrite_entries.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/recover_contiguous_chains.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/recover_expanded_strings.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_pg16.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_serializer.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_raw29.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/active/parse_archive_headers.py
```

The first two commands verify preserved evidence without executing Lua. The
replay and extraction commands print JSON reports; they do not execute Lua or
modify artifacts. The archive-header command prints corrected candidates and
gaps without executing Lua or modifying artifacts.

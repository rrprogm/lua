# Next-version supplement: new developments

Use this supplement after [NEXT_VERSION_PROMPT.md](NEXT_VERSION_PROMPT.md).
It is newer than that document; where the two conflict, this supplement wins.

## Latest developments

- `scripts/analyze_exact_buffers.py`, `artifacts/exact_buffer_containers.json`,
  and `verify_exact_buffers.py` preserve the exact-buffer/container result:
  all 281 mapped marker records match preserved buffers by SHA-256, and the
  independent 2,087-byte record is buffer 622, for 282 marker buffers total.
  Every record has an in-bounds `u32le` count region and exactly one tail
  candidate satisfying the preserved `0x84`/six-symbol rule; every intermediate
  region is four-byte aligned. Rank normalization gives the canonical header
  and tail signature in all 282 records, but the mapping is constructed from
  the tested positions and does not decode the body or prove prototype fields.
  The verifier passes 2,845 checks; PR #5 is unchanged.
- Earlier PR #3 commit `26ba904` adds selected raw research evidence in addition
  to the compact artifacts. New material includes source-frame dumps, targeted
  construction and register captures, resize/prefix traces, SETLIST output,
  decoded proto annotations, extracted VM sources, and the capture script.
- `artifacts/keygen_callstack_callstack1_62646.txt` now exists and contains
  `FRAME` records at saved PCs `508`, `7890`, and `870`, with the target value
  `3338305603` in the relevant register slots. Any earlier statement that no
  call-stack result is available is obsolete.
- The call-stack producer is still unresolved. The frame records are evidence
  to decode, not a completed answer.
- `scripts/replay_frame_chain.py` and
  `artifacts/keygen_frame_chain_replay.json` preserve a new offline raw-IR
  check of the initial affine frame chain. Using Luau truthiness and deriving
  the initial validation input by modular inversion reproduces all three
  preserved output pairs: `(112216433,16508204)`,
  `(180547503,167496318)`, and `(122146949,21864056)`. The derived input is
  only a validation checkpoint, not a general encoder seed. Later full-width
  words and the `Pg=1496` caller overlay remain unresolved. The `Pg16` final
  writer is replayed, but its upstream producer and run initialization remain
  open; this is not a complete table replay or a parity claim.
- `LURAPH15_STRUCTURAL_NOTES.md` and
  `artifacts/luraph15_structural_evidence.json` record selected static helper
  evidence from the preserved Luraph v15.0 pure-math sample. This is structural
  analogue material only: it does not supply Speed constants or establish
  v15.2 parity. The original sample and executable harness are not included.
- The next research checkpoint adds `scripts/replay_guest_vm.py` and
  `artifacts/keygen_guest_vm_replay.json`, which reproduce the preserved
  mode-114 frame chain with explicit handler operations and a next-frame probe.
  The nested R cell is abstracted by `up[2]`, and helper side effects are not
  modeled; this is still not a complete table replay.
- `scripts/replay_recursive_counter.py`,
  `artifacts/keygen_recursive_counter_replay.json`, and
  `verify_recursive_counter.py` preserve a bounded recursive-counter consistency
  replay. The root is vararg `1`; modular inversion derives initial state
  `135223155`, and the model matches the exact `1..19998` counter hash, the
  preserved three-frame chain, terminal examples, and first word `21864056`.
  The derived state is not independent encoder-randomness recovery, `up3`'s
  identity remains unverified, and later word producers and parity remain open.
- `scripts/audit_guest_modes.py`, `artifacts/keygen_guest_mode_audit.json`, and
  `verify_guest_modes.py` preserve an exact offline audit of the mode-52 PC
  `191` self-modifying XOR rewrite and standalone mode-52/mode-209 affine
  blocks. All 13 rewritten entries match `raw_5.txt`; the rewritten
  `209:165..177`, `52:159..164`, and `52:181..190 -> 52:257 -> 52:159..164`
  paths match independent formulas and the preserved CFG. The mode-114 PC `113`
  handoff to `(209,76)` is also confirmed. Terminal full-VM propagation remains
  exploratory only: raw-5's `up3` and other helper values are not modeled, so
  the quoted terminal pairs are not runtime ground truth or a parity claim.
- `scripts/analyze_pc506_caller.py`, `artifacts/keygen_pc506_caller.json`, and
  `verify_pc506_caller.py` preserve the static caller dataflow for the captured
  `(3338305603, 4)` pair. PC `7880..7888` computes `fn=R11[U7[1496]]`,
  `arg1=R11[U8[1496]]`, and `arg2=U31[1496]`, then calls `R18(R19,R20)`.
  `U7`, `U8`, and `U31` are annotated proto upvalue slots, distinct from
  raw-CFG symbolic `upN` box aliases. The SETLIST events and recovered table entries `82..85` independently match
  the pair. The PC-coordinate saved-PC reading is supported by adjacent
  instructions but is not assumed universal; the upvalue names are now mapped,
  but runtime upvalue/table contents and the original generator remain unresolved.
- `scripts/extract_upvalue_map.py`, `artifacts/keygen_upvalue_map.json`, and
  `verify_upvalue_map.py` preserve a pointer-free extraction of all 32 annotated
  upvalue names and local register names from the source-frame dump. They confirm
  `U7=L`, `U8=K`, `U31=O`, and `R11=X`, and cross-check the live `o`, `L`, `K`,
  and `q` arrays. The runtime values at index `1496` are still not recovered.
- `scripts/analyze_pc1780_handoff.py`,
  `artifacts/keygen_pc1780_handoff.json`, and `verify_pc1780_handoff.py` preserve
  the static PC `1772..1783` nested-box handoff and its independent operand-order
  cross-check. The preserved `SETTABLE A B C` convention is
  `R[B][R[C]] = R[A]`, and `GETTABLEN` uses key `C+1`; PC `1769..1770` independently
  corroborates this against the mode-114 `y=1` source. At `Pg=144`, the live arrays
  and frame decode to `f=U10[2]`, `f[4]=129`, and `f[5][129]=X[3]=21864056`, with
  `X[5]=122146949` retained as the first result. The mode-209 caller is likewise
  fixed as opcode `22`, `X[L[1496]](X[K[1496]],O[1496])`, with captured arguments
  `(3338305603,4)`. Runtime table identities, the `Pg=1496` overlay contents, and
  the original value producer remain unresolved; this is not a complete table
  replay or a parity claim.
- `scripts/replay_raw29.py`, `artifacts/raw29_replay.json`, and
  `verify_raw29.py` preserve an exact offline replay of the raw-29 buffer
  transform. Its model is `s0=(t+adjusted_initial) mod 256`, then
  `s=(133*s+15) mod 256` before each byte and
  `output=input XOR t XOR s`, with `t=K XOR y` and
  `adjusted_initial=(c0-t) mod 256`. The known 2,087-byte record matches for
  both reduced solutions `(c0=71,t=135)` and `(c0=199,t=7)`, both with adjusted
  initial `192`. The replay also covers 389 unambiguous archive records and
  2,076 additional preserved solution replays with zero mismatches. This
  clarifies the reduced representation only; it does not recover original K/y
  pairs, the parameter generator, or parity.
- `scripts/replay_raw18.py` and `artifacts/raw18_replay.json` preserve four
  exact raw-18 CFG replays. The simplified formula is FNV-1a-style multiplication
  by `16777619` modulo `2^32`, with initial value `2166136261` and final XOR
  `1902236191`. It is a separate hash lead, not an identified key-table producer.
- `scripts/extract_setlist_stream.py` and `artifacts/keygen_setlist_stream.json`
  preserve a pointer-free PC-506 stream: 40 `(value, 4)` candidates, 39 matched
  recovered words in order, 108 matched byte events, and one unmatched `(4, 4)`
  candidate at sequence `1558671`. `generator_index_evidence.json` records the
  raw-5 `vararg + 1`/`up3` pattern and `19997`/`19998` terminal comparisons,
  including the different-overlay warning for the `19997` constants.
- `scripts/replay_pg16.py` and `artifacts/pg16_replay.json` now replay the
  preserved `raw_11` writer against all 108 singleton byte events. Each call
  reads `vararg[1]`, increments persistent `up1`, and writes
  `up2[up1] = input % 256`; all three runs (`5–81`, `150–174`, and `223–228`)
  match the recovered bytes. The final writer operation is therefore verified,
  but the caller supplying each byte and the establishment of each run's initial
  `up1`/`up2` remain unresolved. This is not a complete table replay or parity
  claim.
- `scripts/replay_serializer.py` and `artifacts/raw9_serializer_replay.json`
  now replay all 147 PC-506 events through the recovered writer CFGs: raw-9/
  Pg23 at `204:23` for the 39 `[word, 4]` inputs and raw-11/Pg16 at `204:16`
  for the 108 singleton bytes. All outputs match entries `1..264` exactly.
  Entry `265` remains on the separate final-byte path. This validates
  serialization semantics only: the input-value producer, runtime caller, and
  byte-for-byte parity remain unresolved.
- `scripts/analyze_setlist_counter.py` and `artifacts/setlist_counter_run.json`
  preserve an exact offline extraction of 19,998 PC-506 singleton events
  containing every integer `1..19998` in order (sequences `1654..601565`). The
  next event is the recovered `(21864056, 4)` candidate at sequence `1554109`.
  This matches raw-5's `19997`/`19998` terminal domain and `r15 + 1`
  continuation, but does not identify `up3`, prove self-recursion, or establish
  the later-word producer. Simple raw-18 hash encodings of the new sequence were
  also checked and did not match a recovered word.
- `scripts/analyze_archive_records.py` and `artifacts/archive_record_map.json`
  preserve the completed archive run/gap check: 392 candidate runs, 186,024
  covered payload bytes, no overlaps, 947 header bytes, 337 gaps totaling
  33,604 bytes, and 22 trailing bytes. Three two-byte runs remain ambiguous
  because multiple plaintext hashes are valid; their parameters are not
  selected. For the 281 records with plaintext `81 0a 29` at bytes `8..10`,
  first occurrences of bytes `17..32` scanned from plaintext offset `0` form
  281 distinct complete 16-value permutations. Additionally, all 281
  unambiguous `0x3f` records have their first `0x84` at `11 + 4*N`, while all
  108 unambiguous `0xb8` records contain no `0x84`; the independent `ur`
  record has `N=193` and its first `0x84` at offset `783`. These are aligned
  four-byte-group observations, not proof of stock instructions or a
  count-prefixed array. This is structural evidence, not a proven prototype
  layout or complete archive decoder.
- `scripts/recover_nonwrite_entries.py`, `artifacts/nonwrite_recovery.json`, and
  `verify_nonwrite.py` preserve a new non-write recovery result: 2,731 canonical
  header candidates produce 30 unique exact gap chains containing 50 entries.
  The reduced `(c0, K XOR y)` solver and structural searches recover 47 entries:
  27 from 77 buffer captures, 19 from reference literals, and one binary record
  from invariants. Forty-six strings are reference-corroborated; only three
  short underdetermined blocks remain unresolved. The binary plaintext hash is
  `c4a03831e5e9d03daf7e452022635abe9a4d049f16c093a3853468ea5f5d96d4`, with
  its first `0x84` at offset `23` (`N=3`). Equivalent representations are
  preserved; original per-block `K`/`y` parameters and encoder randomness are
  not recovered.
- `scripts/recover_contiguous_chains.py`,
  `artifacts/contiguous_archive_chains.json`, and `verify_contiguous.py` preserve
  a broader filtered archive map: 220 exact contiguous chains with 593 distinct
  reference-corroborated plaintexts and zero interval overlaps. The known and
  contiguous intervals cover 194,862 bytes, leaving 25,735 unclassified.
  Deduplication with the original report gives 613 unique entries and 610
  recovered plaintexts; only the three short blocks remain unresolved. This is
  a high-confidence string-pool map, not a complete archive decoder.
- `scripts/recover_expanded_strings.py`,
  `artifacts/expanded_string_recovery.json`, and `verify_expanded_strings.py`
  preserve a broader offline archive pass. It tests canonical headers in the
  remaining intervals against preserved buffers and reference literals without
  using recovered plaintexts as candidates. It accepts 345 new non-overlapping,
  printable string entries (3,592 payload bytes), each with one exact
  reduced-transform solution set and independent reference/buffer
  corroboration. Six ambiguous candidates remain excluded. A separate binary
  record at header offset `173438` matches all 2,087 bytes of
  `recovered_2087.bin`. Including existing intervals, 201,498 bytes are covered
  and 19,099 remain unclassified. This is a string-pool/map result, not a
  complete archive decoder or original `K`/`y` recovery.
- Current portable verification results are `OK 2845 checks` from
  `verify_exact_buffers.py`, `OK 5783 checks` from `verify_research.py`,
  `OK 83 key-generation checks` from `verify_keygen.py`,
  `OK 48 guest-mode checks` from `verify_guest_modes.py`,
  `OK 35 PC-506 caller checks` from `verify_pc506_caller.py`,
  `OK 36 upvalue-map checks` from `verify_upvalue_map.py`,
  `OK 32 recursive-counter checks` from `verify_recursive_counter.py`,
  `OK 67 PC-1780 handoff checks` from `verify_pc1780_handoff.py`,
  `OK 37 raw-29 replay checks` from `verify_raw29.py`,
  `OK 1027 non-write recovery checks` from `verify_nonwrite.py`,
  `OK 11665 contiguous-chain checks` from `verify_contiguous.py`, and
  `OK 9114 expanded-string checks` from `verify_expanded_strings.py`.

## Environment and scope

- Do not assume `/tmp/luraph-work` exists. Use the repository-contained files.
- Runtime pointers and paths inside raw captures are run-specific provenance;
  do not hardcode them.
- Multi-gigabyte traces, duplicate capture variants, generated samples,
  executable sample harnesses, secrets, and modified Luau source/build files
  are not included.
- PR #3 remains documentation/artifact-only. Implementation changes belong on
  the implementation branch/PR #5. PR #2 remains untouched.
- The PC `506` input-value producer remains open. The static PC `1780`/`1781`
  nested-box handoff is decoded and verified, but its runtime table identity and
  the `Pg=1496` caller overlay contents remain open. The writer-specific replay
  covers entries `1..264`, but the input-value producer/run initialization and
  final entry `265` remain open. Do not claim byte-for-byte parity.

## Updated next actions

1. Read `NEXT_VERSION_PROMPT.md` and this supplement, then run all twelve portable
   verifiers plus `scripts/replay_frame_chain.py`, `scripts/replay_guest_vm.py`,
   `scripts/replay_recursive_counter.py`, `scripts/audit_guest_modes.py`,
   `scripts/analyze_pc506_caller.py`, `scripts/analyze_pc1780_handoff.py`,
   `scripts/replay_raw18.py`, `scripts/extract_setlist_stream.py`, `scripts/analyze_setlist_counter.py`,
   `scripts/analyze_archive_records.py`, `scripts/analyze_exact_buffers.py`,
   `scripts/recover_nonwrite_entries.py`,
   `scripts/recover_contiguous_chains.py`, `scripts/recover_expanded_strings.py`,
   `scripts/replay_serializer.py`, and `scripts/replay_raw29.py`.
2. Analyze `artifacts/keygen_callstack_callstack1_62646.txt` and map its saved
   PCs through `artifacts/x_proto_decoded_annotated.txt` to identify the
   producer of `(3338305603, 4)`. Use the static caller dataflow in
   `artifacts/keygen_pc506_caller.json`, `artifacts/keygen_upvalue_map.json`,
   the SETLIST stream, and the verified raw-9 writer-specific replay to follow all
   word candidates, but do not assume the `(4, 4)` candidate is a table word or
   that serialization proves the producer. The names `U7=L`, `U8=K`, `U31=O`, and
   `R11=X` are verified; recover their runtime contents at index `1496` without
   treating the static call-site expression as those values.
3. Trace the raw-5 `up3(vararg + 1)` continuation and the `19997`/`19998`
   terminal paths using `generator_index_evidence.json`,
   `artifacts/setlist_counter_run.json`,
   `artifacts/keygen_recursive_counter_replay.json`, and the standalone block
   audit in `artifacts/keygen_guest_mode_audit.json`. The bounded replay matches
   the counter hash and frame chain, but keep the different overlays separate;
   do not combine the `19997` constants with PC-1780 arrays or treat the model as
   proof of self-recursion. The audit's terminal pairs remain exploratory until
   the helper values are recovered.
4. Analyze `artifacts/exact_buffer_containers.json` together with
   `artifacts/archive_record_map.json`, the 282 marker buffers,
   `artifacts/contiguous_archive_chains.json`, and
   `artifacts/expanded_string_recovery.json` to determine whether their
   permutations, count regions, and prefixes describe prototype serialization.
   Classify the remaining 19,099 bytes without treating the constructed
   normalization as proven field order or using ambiguous candidates as
   plaintext ground truth.
5. Build and validate an offline replay using `keygen_source_arrays.json`,
   `keygen_construction_summary.json`, and all 265 bytes in
   `keygen_265_key_verified.bin`; do not hardcode the table.
6. Use the verified static PC `1780`/`1781` handoff in
   `artifacts/keygen_pc1780_handoff.json` to identify the runtime nested destination,
   then identify the caller supplying each `Pg16` `vararg[1]` byte and each run's
   initial `up1`/`up2`. The final writer operation is verified by `replay_pg16.py`;
   do not infer an upstream recurrence from the modulus alone.
7. For the three unresolved short non-write blocks, retain ambiguous candidates
   rather than promoting them to ground truth. Use the recovered 47-entry map
   for further archive analysis; do not treat unverified header candidates as
   plaintext ground truth.
8. Only after the format behavior is verified, implement focused changes on
   the implementation branch/PR #5 and rerun the required test matrices.

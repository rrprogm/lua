# Research artifacts

All paths below are relative to this directory.

## Packed final buffers

`all_buffers.bin` contains 5,934 final buffer captures in dump order. Each
record is:

```text
uint32_le length || length bytes of buffer contents
```

`all_buffers_index.json` contains the 1-based buffer ID, record offset, length,
and SHA-256 for every record. The offset points to the length prefix, not to
the first content byte. Buffer 620 is the 220,597-byte large buffer; buffer 622
is the 2,087-byte `ur` output; buffer 596 is the 11,686-byte second-stage output
buffer.

Final buffers can have been scrubbed or modified after the operation being
studied. Use `large_buffer_copy_source.bin` for the exact pre-transform large
buffer input rather than assuming a final buffer still contains its original
contents.

## Recovered transform inputs and outputs

- `outer_input.bin` — 381,710 captured bytes for the outer 5-to-4 decoder.
- `decoded_payload.bin` — 305,368 bytes produced by that decoder.
- `stage1_input.bin`, `stage1_output.bin`, `rc4_keystream.bin` — 305,520-byte
  first XOR/RC4 capture and its generated stream.
- `rc4_Sbox.json`, `sbox_1.json` — captured 256-entry RC4 state permutations.
- `stage2_input.bin`, `stage2_output.bin`, `stage2_keystream.bin` — 11,684-byte
  second XOR capture.
- `stage2_output_buffer.bin` — the full 11,686-byte output buffer, including
  the final `f6 f6` bytes.
- `large_buffer_copy_source.bin` — exact 220,597-byte source copied into the
  large buffer before its independent block transforms.
- `ur_input_2087.bin` — exact 2,087-byte input at large-buffer offset 173441.
- `recurrence_2087.bin` — the 2,087 recurrence outputs `E_n` for initial state
  71.
- `recovered_2087.bin` — recovered plaintext for that `ur` operation.

## Key-generation evidence

The newer stage-3 key-generation work is preserved in compact form:

- `keygen_265_key_verified.bin` — exact 265-byte recovered table.
- `keygen_265_key_verified.txt` — the same table as hexadecimal.
- `keygen_265_final_s.bin` — final S-box after the verified 265-round KSA.
- `stage2_key.txt` — exact 44-byte stage-2 key recovered for the preserved Speed
  sample.
- `keygen_source_arrays.json` — live one-based `o`, `L`, `K`, and `q` arrays,
  each with 257 entries, captured at the PC `1780` source-frame read. Runtime
  pointers and raw trace rows are intentionally excluded.
- `keygen_construction_summary.json` — construction runs, writer register
  roles, serialization runs, recurrence examples, and unresolved-path notes.
- `keygen_frame_chain_replay.json` — a portable raw-IR replay of the initial
  three-frame affine chain. The script derives its initial validation input by
  modular inversion and reproduces `(112216433,16508204)`,
  `(180547503,167496318)`, and `(122146949,21864056)`. This is only the initial
  segment: it does not generate later full-width words or the complete table,
  and the derived input is not a general encoder seed. See
  `../scripts/replay_frame_chain.py`.
- `keygen_recursive_counter_replay.json` — a bounded offline consistency replay
  of the raw-5 recursive-counter model. It derives the initial state by modular
  inversion, checks the ordinary and terminal affine transitions, matches the
  exact `1..19998` counter hash, reproduces the preserved three-frame chain, and
  matches the first serialized word `21864056`. The root is vararg `1`; the
  derived state `135223155` is not independent encoder-randomness recovery, and
  `up3`'s identity, later words, and runtime parity remain unresolved. See
  `../scripts/replay_recursive_counter.py` and `../verify_recursive_counter.py`.
- `keygen_guest_vm_replay.json` — a direct mode-114 guest replay of the same
  initial frame chain, including the next-frame probe. The nested R cell is
  abstracted by `up[2]`; helper side effects are not modeled. This is not a
  complete table replay. See `../scripts/replay_guest_vm.py`.
- `keygen_guest_mode_audit.json` — an offline audit of the preserved mode-52
  self-modifying XOR overlay and standalone mode-52/mode-209 affine blocks.
  It checks all 13 rewritten instruction entries against `raw_5.txt`, verifies
  the mode-114 `(209,76)` handoff, and regenerates every standalone path and
  formula byte-for-byte. Terminal caller propagation remains exploratory because
  the raw-5 `up3` and other helper values are unresolved. See
  `../scripts/audit_guest_modes.py` and `../verify_guest_modes.py`.
- `keygen_pc506_caller.json` — static caller dataflow for the captured
  `(3338305603, 4)` pair. It maps the PC-coordinate saved-PC evidence to the
  `506` SETLIST neighborhood and decodes PC `7880..7888` as
  `fn=R11[U7[1496]]`, `arg1=R11[U8[1496]]`, and `arg2=U31[1496]`, followed by
  `R18(R19,R20)` at PC `7888`. `U7`, `U8`, and `U31` are annotated proto
  upvalue slots, not raw-CFG symbolic `upN` box aliases. The SETLIST events and recovered table word are
  independently corroborated. Runtime upvalue/table contents and a universal
  saved-PC mapping remain unresolved. See
  `../scripts/analyze_pc506_caller.py` and `../verify_pc506_caller.py`.
- `keygen_pc1780_handoff.json` — pointer-free static decode of the PC `1772..1783`
  nested-box handoff and mode-209 opcode-22 caller. It verifies the `SETTABLE` and
  `GETTABLEN` operand conventions, the live `Pg=144` entries, and the exact write
  `f[5][129]=21864056`; runtime table identities, the `Pg=1496` overlay contents,
  and the original producer remain unresolved. See
  `../scripts/analyze_pc1780_handoff.py` and `../verify_pc1780_handoff.py`.
- `keygen_upvalue_map.json` — pointer-free extraction of all 32 annotated
  upvalue names and local register names from the preserved source-frame dump.
  It confirms `U7=L`, `U8=K`, `U31=O`, and `R11=X`, and cross-checks the four
  live arrays against `keygen_source_arrays.json`. It does not recover the
  runtime values at index `1496`. See `../scripts/extract_upvalue_map.py` and
  `../verify_upvalue_map.py`.
- `exact_buffer_containers.json` — 282 exact marker-buffer rows with SHA-256
  matches, count/word-region bounds, unique tail offsets, intermediate lengths,
  and diagnostic rank normalization. It includes 281 archive-map matches plus
  independent buffer 622 (`recovered_2087.bin`). The normalization is constructed
  from the tested positions and does not decode the record body or prove
  prototype semantics. Reproduce with `../scripts/analyze_exact_buffers.py` and
  check with `../verify_exact_buffers.py`.
- `raw29_replay.json` — exact raw-29 reduced-transform replay for the known
  2,087-byte record, 389 unambiguous archive records, and 2,076 additional
  preserved solution replays. It verifies `t=K XOR y` and
  `adjusted_initial=(c0-t) mod 256` with zero mismatches, without recovering
  original K/y pairs. See `../scripts/replay_raw29.py` and
  `../verify_raw29.py`.
- `raw18_replay.json` — four raw-18 CFG replays and the independently checked
  simplified formula `h=2166136261`, then `h=((h XOR b)*16777619) mod 2^32`
  per input byte, with final `h XOR 1902236191`. It is a separate hash lead,
  not an identified key-table producer. See `../scripts/replay_raw18.py`.
- `keygen_setlist_stream.json` — pointer-free extraction of the PC-506 output
  stream: 40 `(value, 4)` candidates, of which 39 match the recovered words in
  order, plus all 108 singleton byte events matching the Pg16 runs. One
  `(4, 4)` candidate at sequence `1558671` remains unmatched. See
  `../scripts/extract_setlist_stream.py`.
- `pg16_replay.json` — per-event `raw_11` writer replay for all 108 byte events
  in runs `5–81`, `150–174`, and `223–228`. It verifies `vararg[1]` input,
  persistent `up1` increment, and `up2[up1] = input % 256`; the upstream byte
  producer and run initialization remain unresolved. See
  `../scripts/replay_pg16.py`.
- `raw9_serializer_replay.json` — per-event writer replay for all 147 PC-506
  events: raw-9/Pg23 for the 39 `[word, 4]` inputs and raw-11/Pg16 for the 108
  singleton bytes. Entries `1..264` reproduce exactly; entry `265` and the
  input-value producer remain unresolved. See `../scripts/replay_serializer.py`.
- `generator_index_evidence.json` — raw-5 `vararg + 1`/`up3` and terminal
  comparisons at `19997`/`19998`, plus related counter evidence from raw-6 and
  raw-8. These are structural leads, not a proven call graph. The raw-5 `19997`
  overlay warning is retained explicitly.
- `setlist_counter_run.json` — exact extraction of 19,998 PC-506 singleton
  events containing `1..19998` in order, followed by the recovered
  `(21864056, 4)` candidate. It correlates the run with raw-5's terminal
  comparisons without proving the `up3` target or self-recursion. See
  `../scripts/analyze_setlist_counter.py`.

Selected raw evidence is also preserved for the next offline analysis:

- `keygen_callstack_callstack1_62646.txt` — `FRAME` records for the PC `506`
  value `3338305603`; the producer remains to be decoded.
- `keygen_source_source1_62288.txt` and `keygen_source_source2_62423.txt` —
  raw source-frame dumps, including the complete live arrays in the latter.
- `keygen_target_target1_61828.txt` and
  `keygen_target_state_target2_62008.txt` — construction writes and register
  states from the targeted captures.
- `keygen_resize_resize1_61482.txt` and `keygen_prefix_prefix1_61703.txt` —
  resize and prefix evidence used to recover the early table writes.
- `keygen_construction_state_clean4_56186.txt` and
  `keygen_all_writes_clean4_56186.txt` — older clean capture provenance; do not
  mix their register snapshots with a different run.
- `keygen_setlist_source2_62423.txt` — SETLIST trace used for the recovered
  word/byte events and the exact `1..19998` singleton-counter run.
- `x_proto_decoded_annotated.txt` — decoded/annotated prototype instructions
  for mapping saved PCs and VM transitions.
- `luraph15_structural_evidence.json` — selected static helper and VM-field
  evidence from the preserved Luraph v15.0 pure-math sample. This is a
  structural analogue only, not Speed or v15.2 ground truth; the original
  sample and executable harness are not included. See
  `../LURAPH15_STRUCTURAL_NOTES.md`.

The table SHA-256 is
`bba3b9a7ada315bd6bf50e79d0d9835450a766d7cdcae8eed8764e37a8de4691`.
The final S-box SHA-256 is
`284476d6a93ad247c1757c9be5395255c42e08c2453d660710ff0396a530ef3c`.
The stage-2 key SHA-256 is
`18bd077df1b9ffb8114805bb1698a1936636d632e89726c0ee626f23f5874567`.

These files support offline replay and verification. They are not a general
encoder key: do not hardcode the table or runtime pointers. Selected raw
captures are included, but their pointers and paths are run-specific provenance.
Multi-gigabyte traces, duplicate capture variants, generated samples, and the
modified scratch Luau runtime are not included in this research bundle.

## Block solutions and reports

- `block_solutions_general.json` — 1,218 candidate solutions covering 391
  distinct write runs. Duplicate buffer candidates and equivalent `y`/state
  representations are intentionally preserved.
- `block_recovery_summary.json` — solutions grouped by source offset and length,
  with header candidates and XOR constants.
- `unmatched_blocks_general.json` — the initial solver's unmatched run at offset
  189, length 86, with seven same-length candidate buffers. This run was
  resolved later as documented in `../HANDOFF.md`; the JSON is retained as
  initial-solver provenance, not as the current gap list.
- `archive_record_map.json` — portable map of all 392 hash-validated candidate
  runs, including the resolved offset-189 run. It records source/header offsets,
  candidate counts, transform parameters where the plaintext is unambiguous,
  plaintext hashes, gaps, and the 281 marker-record first-occurrence
  permutations, aligned pre-`0x84` four-byte-group counts, and the exact
  `0x3f`/`0xb8` tag partition. Three two-byte runs with multiple plaintext
  candidates remain explicitly ambiguous. The independent `recovered_2087.bin`
  check records `N=193` before offset `783`. This is not a complete archive
  decoder or a proof of prototype field order or stock instruction layout.
  Reproduce with `../scripts/analyze_archive_records.py`.
- `nonwrite_recovery.json` — unique canonical header chains in 30 otherwise
  unclassified gaps, covering 50 entries. It recovers 47 entries: 27 from 77
  preserved-buffer captures, 19 from reference literals, and one binary record
  from structural invariants. Forty-six strings are reference-corroborated;
  only three short blocks remain unresolved. It preserves exact plaintexts and
  equivalent transform representations, not original encoder parameters. Reproduce with
  `../scripts/recover_nonwrite_entries.py` and check with `../verify_nonwrite.py`.
- `contiguous_archive_chains.json` — 220 exact contiguous chains containing
  593 distinct reference-corroborated plaintexts, with zero interval overlaps.
  Combined with the known records, these cover 194,862 bytes; deduplication with
  the original report gives 613 unique entries and 610 recovered plaintexts.
  The remaining 25,735 bytes are unclassified. Reproduce with
  `../scripts/recover_contiguous_chains.py` and check with `../verify_contiguous.py`.
- `expanded_string_recovery.json` — 345 additional non-overlapping printable
  string entries with exact reduced-transform replay and independent
  reference/buffer corroboration, six excluded ambiguous candidates, and one
  binary record at header offset `173438` matching all 2,087 bytes of
  `recovered_2087.bin`. Including existing intervals, 201,498 bytes are covered
  and 19,099 remain unclassified. Reproduce with
  `../scripts/recover_expanded_strings.py` and check with
  `../verify_expanded_strings.py`.
- `archive_headers_corrected.txt` — header/gap report using big-endian 7-bit
  varint groups.
- `archive_gaps_superseded.out` — old report with the incorrect little-endian
  varint interpretation; retained only as provenance.
- `prefixes.out` — captured read/write prefix observations.
- `proto23_arrays.json`, `live23_arrays.json` — prototype/live VM array
  comparisons. The live-versus-dump delta is contaminated by the deobfuscator
  restoration pass and is not a payload key.

`SHA256SUMS.txt` records sizes and hashes for the preserved artifacts and the
reference hashes. `reference_recovered.lua` is the recovered reference source,
not an executable harness. The original obfuscated sample and dynamic harnesses
are not included.

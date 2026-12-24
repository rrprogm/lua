# Next-version supplement: new developments

Use this supplement after [NEXT_VERSION_PROMPT.md](NEXT_VERSION_PROMPT.md).
It is newer than that document; where the two conflict, this supplement wins.

## Latest developments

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
  words, the `Pg=1496` caller overlay, and the `Pg16` recurrence remain unresolved;
  this is not a complete table replay or a parity claim.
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
- Current portable verification results are `OK 1400 checks` from
  `verify_research.py` and `OK 57 key-generation checks` from `verify_keygen.py`.

## Environment and scope

- Do not assume `/tmp/luraph-work` exists. Use the repository-contained files.
- Runtime pointers and paths inside raw captures are run-specific provenance;
  do not hardcode them.
- Multi-gigabyte traces, duplicate capture variants, generated samples,
  executable sample harnesses, secrets, and modified Luau source/build files
  are not included.
- PR #3 remains documentation/artifact-only. Implementation changes belong on
  the implementation branch/PR #5. PR #2 remains untouched.
- The PC `506` producer, PC `1780`/`1781` handoff, and `Pg16` byte recurrence
  remain open. Do not claim byte-for-byte parity.

## Updated next actions

1. Read `NEXT_VERSION_PROMPT.md` and this supplement, then run both portable
   verifiers plus `scripts/replay_frame_chain.py`, `scripts/replay_guest_vm.py`,
   `scripts/replay_raw18.py`, and `scripts/extract_setlist_stream.py`.
2. Analyze `artifacts/keygen_callstack_callstack1_62646.txt` and map its saved
   PCs through `artifacts/x_proto_decoded_annotated.txt` to identify the
   producer of `(3338305603, 4)`. Use the new SETLIST stream to follow all word
   candidates, but do not assume the `(4, 4)` candidate is a table word.
3. Trace the raw-5 `up3(vararg + 1)` continuation and the `19997`/`19998`
   terminal paths using `generator_index_evidence.json`. Keep the different
   overlays separate; do not combine the `19997` constants with PC-1780 arrays.
4. Build and validate an offline replay using `keygen_source_arrays.json`,
   `keygen_construction_summary.json`, and all 265 bytes in
   `keygen_265_key_verified.bin`; do not hardcode the table.
5. Decode the PC `1780`/`1781` handoff and recover the `Pg16` cross-call byte
   recurrence using the preserved raw source, target-state, and annotated-proto
   evidence. The modulus `256` and final write are established; initialization
   and advancement of `X[15]` remain open.
6. Only after the format behavior is verified, implement focused changes on
   the implementation branch/PR #5 and rerun the required test matrices.

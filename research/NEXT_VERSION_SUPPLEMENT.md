# Next-version supplement: new developments

Use this supplement after [NEXT_VERSION_PROMPT.md](NEXT_VERSION_PROMPT.md).
It is newer than that document; where the two conflict, this supplement wins.

## Latest developments

- PR #3 head commit `26ba904` adds selected raw research evidence in addition
  to the compact artifacts. New material includes source-frame dumps, targeted
  construction and register captures, resize/prefix traces, SETLIST output,
  decoded proto annotations, extracted VM sources, and the capture script.
- `artifacts/keygen_callstack_callstack1_62646.txt` now exists and contains
  `FRAME` records at saved PCs `508`, `7890`, and `870`, with the target value
  `3338305603` in the relevant register slots. Any earlier statement that no
  call-stack result is available is obsolete.
- The call-stack producer is still unresolved. The frame records are evidence
  to decode, not a completed answer.
- Current portable verification results are `OK 1385 checks` from
  `verify_research.py` and `OK 44 key-generation checks` from
  `verify_keygen.py` after adding the structural evidence manifest entry. The
  archive-header parser also completed successfully.
- `LURAPH15_STRUCTURAL_NOTES.md` and
  `artifacts/luraph15_structural_evidence.json` record selected static helper
  evidence from the preserved Luraph v15.0 pure-math sample. This is structural
  analogue material only: it does not supply Speed constants or establish
  v15.2 parity. The original sample and executable harness are not included.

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
   verifiers.
2. Analyze `artifacts/keygen_callstack_callstack1_62646.txt` and map its saved
   PCs through `artifacts/x_proto_decoded_annotated.txt` to identify the
   producer of `(3338305603, 4)`.
3. Build and validate an offline replay using `keygen_source_arrays.json`,
   `keygen_construction_summary.json`, and all 265 bytes in
   `keygen_265_key_verified.bin`; do not hardcode the table.
4. Decode the PC `1780`/`1781` handoff and recover the `Pg16` byte recurrence
   using the preserved raw source, target-state, and annotated-proto evidence.
5. Only after the format behavior is verified, implement focused changes on
   the implementation branch/PR #5 and rerun the required test matrices.

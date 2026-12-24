# Luraph reverse-engineering research handoff

This directory is a compact research snapshot for continuing the clean-room
Luraph FiveM obfuscator investigation. It is **not** a claim of complete Luraph
v15.2 compatibility, byte-for-byte parity, or a finished obfuscator.

Start with [HANDOFF.md](HANDOFF.md) for the recovered formats, current state,
and prioritized next steps. For the next session, use
[NEXT_VERSION_PROMPT.md](NEXT_VERSION_PROMPT.md); it is self-contained and uses
repository-relative artifacts rather than requiring `/tmp/luraph-work`.
[REJECTED_APPROACHES.md](REJECTED_APPROACHES.md) records approaches that were
tried and why they were abandoned.

## Verify the preserved evidence

From the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_research.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_keygen.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_nonwrite.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_contiguous.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_expanded_strings.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_guest_modes.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_pc506_caller.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_pc1780_handoff.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_raw29.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_exact_buffers.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_upvalue_map.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_recursive_counter.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_frame_chain.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_recursive_counter.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_guest_vm.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_raw18.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/extract_setlist_stream.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/analyze_setlist_counter.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/analyze_archive_records.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/recover_nonwrite_entries.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/recover_contiguous_chains.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/recover_expanded_strings.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_pg16.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_serializer.py
```

`verify_pc1780_handoff.py` additionally checks the preserved PC `1772..1783`
nested-box write, the `SETTABLE`/`GETTABLEN` operand conventions, the live
`Pg=144` array entries, and the mode-209 opcode-22 caller dataflow. It does not
recover runtime table identities or the original value producer.

`verify_raw29.py` checks the raw-29 reduced buffer-transform mapping and all
2,467 preserved solution replays, including the independent 2,087-byte record.
It does not recover original K/y pairs or the parameter generator.

`verify_exact_buffers.py` regenerates and checks 282 exact marker-buffer
container rows, including 281 archive-map matches and the independent buffer
622 reference. It verifies the count region, unique tail rule, alignment, and
diagnostic normalization without claiming to decode the record body.

The verifiers and replay need only Python 3 and the files in this directory. The first
checks the outer decoder, RC4 stream, both XOR stages, the `ur` recurrence, all
packed buffer hashes, and every recovered large-buffer block solution. The
second checks the recovered 265-byte table, final S-box, stage-2 key, live
key-generation arrays, recurrence examples, and serialization coverage. The
third checks exact non-write header chains, all 77 buffer matches, 19 reference
literal matches, one binary-invariant match, equivalent transform
representations, and reference-source corroboration for 46 strings. The fourth
checks 220 contiguous chains, 593 distinct reference strings, interval
overlaps, and the combined 613-entry/610-recovered map. The fifth checks 345
additional corroborated strings, the preserved 2,087-byte binary record,
ambiguity exclusion, and the resulting 19,099-byte unclassified remainder. None
executes the reference sample or any probe.

## Contents

- `HANDOFF.md` — goals, exact findings, repository state, and next steps.
- `NEXT_VERSION_PROMPT.md` — copy/paste prompt for a session without scratch
  paths; includes the current checklist and immediate offline actions.
- `NEXT_VERSION_SUPPLEMENT.md` — newer evidence and updated next actions; read
  it after the original prompt and treat it as authoritative on conflicts.
- `verify_keygen.py` — portable verification of the compact key-generation
  evidence.
- `verify_nonwrite.py` — portable verification of non-write header chains and
  recovered string-pool evidence.
- `verify_contiguous.py` — portable verification of the larger contiguous
  archive-chain map and coverage accounting.
- `verify_expanded_strings.py` — portable verification of the expanded
  corroborated string map and preserved binary record.
- `verify_exact_buffers.py` — portable exact-buffer and marker-container
  invariant verification; it does not decode record bodies.
- `REJECTED_APPROACHES.md` — failed experiments and superseded interpretations.
- `scripts/active/` — analysis and probe scripts from the investigation.
- `scripts/rejected/` — superseded scripts; do not treat their conclusions as
  authoritative.
- `probes/` — recovered Lua/Luau handlers, VM dumps, and instrumentation
  sources. These are untrusted research artifacts, not code to run casually.
- `artifacts/` — recovered binaries, JSON solutions, reports, hashes, and
  selected raw key-generation captures. Multi-gigabyte traces and executable
  sample harnesses are deliberately not included.
- `verify_research.py` — offline integrity and algorithm verifier.

Many original scripts contain scratch paths under `/tmp/luraph-work` and
absolute paths for the two public deobfuscator clones. Adapt those paths before
rerunning them. The offline verifiers, `scripts/replay_frame_chain.py`, and
`scripts/active/parse_archive_headers.py` are the portable entry points.

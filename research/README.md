# Luraph reverse-engineering research handoff

This directory is a compact research snapshot for continuing the clean-room
Luraph FiveM obfuscator investigation. It is **not** a claim of complete Luraph
v15.2 compatibility, byte-for-byte parity, or a finished obfuscator.

Start with [HANDOFF.md](HANDOFF.md) for the recovered formats, current state,
and prioritized next steps. [REJECTED_APPROACHES.md](REJECTED_APPROACHES.md)
records approaches that were tried and why they were abandoned.

## Verify the preserved evidence

From the repository root:

```bash
python3 research/verify_research.py
```

The verifier needs only Python 3 and the files in this directory. It checks the
outer decoder, RC4 stream, both XOR stages, stage-one buffer composition, the
`ur` recurrence, all packed buffer hashes, and every recovered large-buffer
block solution. It does not execute the reference sample or any probe.

To also verify the original sample's static `Ej`/`Fj` payload substitution, run
`scripts/active/verify_static_payload.py` with the caomod2077 sample path. To
verify the second sample's distinct outer decoder, run
`scripts/active/verify_blox_outer.py` with its `Blox Fruit.lua` path. Both checks
are optional and do not require executing a sample.

## Contents

- `HANDOFF.md` — goals, exact findings, repository state, and next steps.
- `REJECTED_APPROACHES.md` — failed experiments and superseded interpretations.
- `scripts/active/` — analysis and probe scripts from the investigation.
- `scripts/rejected/` — superseded scripts; do not treat their conclusions as
  authoritative.
- `probes/` — recovered Lua/Luau handlers, VM dumps, and instrumentation
  sources. These are untrusted research artifacts, not code to run casually.
- `artifacts/` — compact recovered binaries, JSON solutions, reports, and
  hashes, including `blox_outer_report.json` for the second sample. Large traces
  and executable sample harnesses are deliberately not included.
- `verify_research.py` — offline integrity and algorithm verifier.

Many original scripts contain scratch paths under `/tmp/luraph-work` and
absolute paths for the two public deobfuscator clones. Adapt those paths before
rerunning them. The offline verifier and `scripts/active/parse_archive_headers.py`
are the portable entry points.

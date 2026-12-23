# Lua/Luau probes and recovered source

These files preserve handler bodies, dispatcher/VM dumps, and instrumentation
used during the investigation. They are untrusted, sample-derived research
artifacts. Do not execute them in a FiveM environment or outside an isolated
sandbox. Dynamic instrumentation was performed only on scratch copies.

Notable files:

- `handler_ur.lua` — 451-byte `ur` handler; its VM branch implements the
  recurrence documented in `../HANDOFF.md`.
- `rc4_closure_492304.lua` — 1,545-byte RC4 closure.
- `payload_interpreter_494798.lua` and `payload_interpreter_495136.lua` —
  recovered payload interpreter candidates, approximately 34 KB each.
- `raw_*.txt`, `map_proto23.out`, `inspect_protos.out`, `scan_raw.out` — compact
  prototype and VM inspection output.

The large unified traces and embedded-sample harnesses were intentionally left
out of the repository. The compact artifacts and offline verifier contain the
results needed to check the recovered transforms without those traces.

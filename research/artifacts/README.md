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
  first XOR/RC4 capture and its generated stream. The input is exactly
  `decoded_payload.bin[76189:] + outer_input.bin[305368:-1]`.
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

## Block solutions and reports

- `block_solutions_general.json` — 1,218 candidate solutions covering 391
  distinct write runs. Duplicate buffer candidates and equivalent `y`/state
  representations are intentionally preserved.
- `block_recovery_summary.json` — solutions grouped by source offset and length,
  with header candidates and XOR constants.
- `unmatched_blocks_general.json` — the one remaining unmatched run: offset
  189, length 86, with seven same-length candidate buffers.
- `archive_headers_corrected.txt` — header/gap report using big-endian 7-bit
  varint groups.
- `archive_gaps_superseded.out` — old report with the incorrect little-endian
  varint interpretation; retained only as provenance.
- `blox_outer_report.json` — compact second-sample decoder parameters, hashes,
  copy-boundary observations, and parity caveats. The Blox sample and its bulk
  runtime captures are not included.
- `prefixes.out` — captured read/write prefix observations.
- `proto23_arrays.json`, `live23_arrays.json` — prototype/live VM array
  comparisons. The live-versus-dump delta is contaminated by the deobfuscator
  restoration pass and is not a payload key.

`SHA256SUMS.txt` records sizes and hashes for the compact artifacts and the
reference hashes. `reference_recovered.lua` is the recovered reference source,
not an executable harness. The original obfuscated sample and dynamic harnesses
are not included.

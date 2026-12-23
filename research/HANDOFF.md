# Luraph research handoff

## Purpose and status

This is a research snapshot, not a finished compatibility claim. The goal was
to reproduce the observable behavior of the supplied Luraph FiveM samples using
clean-room analysis and the public deobfuscator research projects. The immediate
technical targets were payload decoding, serialization, loader/VM behavior, and
encoder randomness.

Do **not** describe the current obfuscator as 100% Luraph-compatible or
byte-for-byte identical. The source implementation in PR #1 explicitly uses a
clean-room instruction set and payload format. Exact reproduction requires
additional evidence, especially for original identifiers and encoder randomness.

PR #1 is the actual source-project change. PR #2 is temporary sample-only
staging and must remain unchanged. This research branch and its pull request
must contain only the research handoff relative to the then-current `main`.

## Reference evidence

The main reference pair was preserved during analysis:

```text
speed_obfuscated.lua
  size:   543,742 bytes
  SHA256: d317134b7056cc2e39ca598620fc3eeb67b01f9ad5ac5fb46c1871895918490c

speed_recovered.lua
  size:   185,481 bytes
  SHA256: c1015ed64d7987897518c45510490c4e2e64d5b65f2efcf4e18521006b07c82e
```

`artifacts/reference_recovered.lua` is the recovered source. The original
obfuscated sample and executable sample harnesses are not included in this
repository bundle. The reference pipeline previously reproduced the recovered
file byte-for-byte; do not rerun it just to recreate the same result.

Other uploaded samples inspected during the work were:

```text
0f123e49ec3e3ea2.lua  283,948 bytes
1081092dd6e8c28f.lua  697,605 bytes
0dc6c0f61cb0fac7.lua  696,766 bytes
```

## Recovered outer decoder

For the speed sample, the outer layer is a base-85-style 5-byte to 4-byte
transform, not plain text. The captured input is 381,710 bytes (76,342 complete
groups), and the output is 305,368 bytes. For each group, subtract 38 from each
input byte to obtain five digits in `0..84`, then accumulate in this exact digit
order:

```text
digit order: [4, 1, 0, 3, 2]
word = 0
for index in [4, 1, 0, 3, 2]:
    word = (word * 85 + digit[index]) mod 2^32
output_group = little_endian_u32(word)
```

The complete 305,368-byte result is in `artifacts/decoded_payload.bin`; its
entropy is approximately 7.9993, so it is still encrypted/encoded data. The
offline verifier checks every group against `artifacts/outer_input.bin`.

## Second sample: Blox Fruit outer decoder

The caomod2077 reference clone also contains an exact original/recovered pair
for `Blox Fruit.lua`:

```text
original:  646,487 bytes
  SHA256: 6dd9eb35957f644934b3e7759dcc7b1c32ffb499a47f21504a0001dfc2d037f7
recovered: 191,163 bytes
  SHA256: 4863cc8547cddd373e90656367305fb0b5587bc476f01482ce7e015e01012063
```

Its `ti` payload is 479,839 bytes. The ten `Zi` substitutions produce 35
replacements and a 479,975-byte outer input with SHA256
`63d9fe3fcaa0c3e0e12c8f0f23148bd2c18adea1a62738e8cc752c9043d0c990`.
This sample uses different outer-decoder parameters from the speed sample:
subtract **33** from each input byte and accumulate digits in exact order
**[2, 3, 0, 1, 4]**, again writing little-endian 32-bit words modulo `2^32`.
The complete decoded payload is 383,980 bytes with SHA256
`995e0a5e5a0480b5cb0c458f7972528c1509756488049d1c1db6deaa4fd74a1b`.
The decoded prefix occupies the first 383,980 bytes of the in-place buffer; the
remaining 95,995 bytes are the unchanged outer-input tail. The resulting
479,975-byte buffer has SHA256
`82a949a601ce80d6400db48a9e81aa4a9b89d4254f70cc4e89de201bfb8381e2`.

Scratch runtime boundary captures established these exact copy relations:

```text
78,582-byte destination = outer_buffer[1240 : 1240+78,582]
400,153-byte buffer[147 : 147+10,047] = 10,047-byte source buffer
295,140-byte destination = 400,153-byte buffer[8902 : 8902+295,140]
```

The first destination is exactly `decoded_payload[1240:1240+78582]`, with
SHA256 `b47d96186af3437baf8f5741420b7a84bbc6a4e6540a949dedafcb9a29f3a6fb`.
The captured buffers are not included in this repository; their later contents
changed, and these relations do not identify either buffer as `K1` or `K2`.
`artifacts/blox_outer_report.json` records the compact values and hashes.

The public larpcorrupt recovery produced a 191,237-byte file containing the
191,163-byte reference recovery byte-for-byte after a 74-byte comment prefix.
That is an observed comparison against the recovered reference, **not** a claim
of byte-for-byte reproduction of the original obfuscated sample or full Luraph
parity. Exact reproduction still requires the isolated original-sample byte
comparison described below.

## First XOR layer and RC4

The first inner transform is an input-independent XOR:

```text
Y[i] = X[i] XOR K1[i]
```

The captured trace contains 76,380 32-bit reads and writes. `X_full.bin` and
`Y_full.bin` are preserved as `stage1_input.bin` and `stage1_output.bin`, each
305,520 bytes. `rc4_keystream.bin` is the corresponding 305,520-byte `K1`
stream.

The handler is preserved as `probes/rc4_closure_492304.lua` (1,545 bytes; original
AST location `2,492227 - 2,493772`). The captured S-box is a permutation of
`0..255`. Standard RC4 PRGA with `i = j = 0`, starting from that captured state,
and packing four generated bytes per little-endian word reproduces the complete
`K1` stream. The verifier regenerates it from `rc4_Sbox.json`; no original key
schedule or secret key is needed for this check.

The first generated words were:

```text
0x3def7e1c  0x93fbdf2f  0x924031f8  0x104a0707
0xf0ee7574  0x59c32dc6  0xca2c698f  0xb586fe9d
```

## Static payload provenance and stage-one composition

The caomod2077 reference clone contains the exact original reference sample
(`sample/+1 Speed Keyboard Escape.lua`, SHA256
`d317134b7056cc2e39ca598620fc3eeb67b01f9ad5ac5fb46c1871895918490c`).
Its `Ej` field is a 381,590-byte long-bracket string beginning with the
four-byte `LPH%` marker. Removing that marker and applying the ten single-byte
substitutions in the `Fj` table (31 replacements in this sample) reproduces
`artifacts/outer_input.bin` exactly. The substitution table and extraction are
implemented in `scripts/active/verify_static_payload.py`; the raw sample is not
added to this repository.

The preserved first inner-layer input also has an exact composition:

```text
stage1_input.bin = decoded_payload.bin[76189:] + outer_input.bin[305368:-1]
```

Both relationships are checked by the offline verifier and the optional static
verifier. They describe provenance and buffer layout, not a new cipher layer or
a byte-for-byte compatibility claim.

## Second XOR layer

The second transform is also input-independent XOR:

```text
Y2 = X2 XOR K2
```

It reads unaligned 32-bit words from the first output buffer at offset `194`
and writes 2,921 words to an 11,686-byte output buffer. The preserved
`stage2_input.bin` is exactly `stage1_output.bin[194:194+11684]`. The transformed
prefix is 11,684 bytes; the final two output bytes are `f6 f6`. The full buffer
is `stage2_output_buffer.bin` (packed capture ID 596).

`K2` is **not** a later slice of the first RC4 stream. Standard RC4 PRGA from
the captured first S-box does not contain it, and searches of the first 20,000,000
generated bytes did not find the target. Its generator remains unresolved.

## The `ur` recurrence

The `ur` handler is preserved as `probes/handler_ur.lua` (451 bytes; original AST
location `2,11657 - 2,12108`). It produces a 2,087-byte output buffer from the
large source buffer. The exact handler arguments identify source offset
**173441** with `z = 0`; an earlier 173439 figure included a two-byte prefix and
is not the exact input offset.

For each byte:

```text
E_n     = (15 + 133 * c_n) mod 256
c_(n+1) = E_n
plain_n = cipher_n XOR E_n XOR 135
```

For this operation the initial state is `c0 = 71`. The exact input is preserved
as `ur_input_2087.bin`, the recurrence outputs as `recurrence_2087.bin`, and the
result as `recovered_2087.bin`. All 2,087 bytes verify. The recovered output has
an 11-byte header `0016131d1a18111b810a29`, followed by 193 little-endian 32-bit
words and a 1,304-byte tail.

## Large-buffer container and block transforms

The large buffer is initially populated by:

```text
buffer620[0:220597] = buffer591[8418:8418+220597]
```

`large_buffer_copy_source.bin` is the exact 220,597-byte source captured at that
copy. Do not substitute a final buffer591 contents or another decoded stream.

The large buffer is a container of independently transformed entries. Entry
headers have a tag byte followed by a **big-endian 7-bit varint length**:

```text
value = 0
for each byte:
    value = (value << 7) | (byte & 0x7f)
    stop when byte < 0x80
```

Examples:

```text
3f52    -> 82
3f8161  -> 225
3f8972  -> 1266
3fc26c  -> 8556
b80c    -> 12
b80a    -> 10
```

This corrects an earlier scratch parser that incorrectly used little-endian
LEB128. `scripts/rejected/analyze_archive_gaps.py` and
`artifacts/archive_gaps_superseded.out` are retained only as superseded
provenance. Use `scripts/active/parse_archive_headers.py` and
`archive_headers_corrected.txt` for the corrected interpretation. The tags
`0x3f` and `0xb8` appear to distinguish entry classes, but their semantics are
still unresolved.

For each solved sequential write block, let `K` be one constant byte for the
block, `y` the block-specific recurrence constant, and `c0` its initial state:

```text
prefill = copy_source_block XOR K
E_n     = (15 + 133 * c_n) mod 256
c_(n+1) = E_n
plain   = prefill XOR (E_n XOR y)
```

There are equivalent representations with `y` and `y XOR 128` plus an adjusted
state; they are not separate cipher blocks. Duplicate output buffers also produce
multiple candidate rows.

The general solver found:

```text
392 captured write runs
391 runs with exact solutions
1,218 candidate solutions (including duplicate/equivalent candidates)
185,938 bytes in unique solved write blocks
1 unmatched run: offset 189, length 86
```

The unmatched run has seven same-length candidate buffers:
`1761, 2908, 3064, 3238, 3421, 3766, 3937` (1-based packed capture IDs).
`buffer.fill` calls mostly scrub the large buffer after a block has been read;
they are not evidence of decompression or of the payload cipher.

This is a block-level result, not a complete archive solution. Non-write entries,
archive gaps, per-block parameter generation, payload serialization, prototypes,
VM loading, and exact encoder randomness remain incomplete.

## VM and prototype artifacts

Recovered interpreter candidates are preserved as:

```text
probes/payload_interpreter_494798.lua  34,495 bytes
  original AST location 2,494721 - 2,529216
probes/payload_interpreter_495136.lua  34,041 bytes
  original AST location 2,495059 - 2,529100
```

Proto 23 has 507-slot arrays corresponding to live VM arrays `L`, `K`, `q`, and
`o`; the JSON files preserve both sides for inspection. Proto 28 has
raw entry `114:3501`, 3,495 raw nodes, and modes `[114, 204, 209, 52]`. The VM is
self-modifying and must not be emulated as a simple static instruction list.
`raw27` is not the target payload prototype, and `--lift 28` previously refused
partial devirtualization with unresolved VM states; use raw/overlay inspection
instead of repeating that lift unchanged.

## Verification

From the repository root, with no Luau installation required:

```bash
python3 research/verify_research.py
python3 research/scripts/active/parse_archive_headers.py
python3 research/scripts/active/verify_static_payload.py \
  /path/to/Deobfuscator-Luraph-V15/sample/+1\ Speed\ Keyboard\ Escape.lua
python3 research/scripts/active/verify_blox_outer.py \
  /path/to/Deobfuscator-Luraph-V15/sample/Blox\ Fruit.lua
```

The offline verifier checks the packed buffer hashes, outer decoder, RC4
regeneration, XOR relations, stage-one composition, `ur` recurrence, and every
general block solution. A successful run starts with `OK` and reports the number
of checks. The two optional static verifiers additionally require their original
reference samples, which are not included in this research bundle. The Blox
verifier checks the sample-specific digit bias and digit order rather than
assuming the speed sample's parameters apply to every encoding.

The source project's existing tests were run in PR #1 with:

```bash
LUAU_AST=/tmp/luraph-work/luau-src/build/luau-ast \
python3 -m unittest discover -s tests -p 'test_*.py'
```

At that snapshot, 18 tests passed. The maximum-settings parity run covered 23
fixtures with both the default self-hosted runtime and `--no-self-host`; runtime
execution and both public deobfuscator recovery paths retained the original
stdout. Those results do not establish Luraph byte parity.

If a future exact-reproduction attempt produces a candidate reference file, the
required final check is a byte comparison against the original
`speed_obfuscated.lua` in an isolated environment, in addition to the hash above.
Do not execute the sample outside the sandbox/deobfuscator environment.

## Prioritized remaining work

1. Parse the remaining archive metadata and non-write entries; resolve the
   offset-189, length-86 unmatched run.
2. Identify how each block's `K`, `y`, and `c0` are generated, and identify the
   second-stage `K2` generator.
3. Recover payload serialization, prototype construction, and VM loading from
   the corrected archive representation.
4. Recover encoder randomness and original identifier behavior before attempting
   any byte-for-byte claim.
5. Keep PR #1 as the source project and PR #2 as sample staging. Keep this
   research PR documentation- and artifact-only.

## Safety and provenance

Dynamic instrumentation was performed only on scratch copies. Do not directly
execute uploaded samples outside the sandbox/deobfuscator environment. The
research bundle excludes the approximately 1.5 GB of traces, generated samples,
Luau build files, and embedded-sample harnesses. A credential scan found no
Discord webhook URL or credential material; literal words such as `webhook` and
`secret` in buffers were not credentials.

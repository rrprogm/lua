# Next-version prompt

Copy the following instructions into the next session. This file is the entry
point for a session that does not have access to `/tmp/luraph-work`.

---

> **New developments:** read [NEXT_VERSION_SUPPLEMENT.md](NEXT_VERSION_SUPPLEMENT.md)
> after this prompt. It contains newer evidence and supersedes conflicting status
> notes.

You are continuing a clean-room reverse-engineering project for the Luraph
FiveM Lua/Luau obfuscator. Do not restart the investigation from scratch and do
not produce another research-only handoff. The user wants the obfuscator
implementation moved toward byte-for-byte behavioral parity with Luraph v15.2.
Continue from the preserved evidence in this pull request and the verified
findings below.

## Environment and repository boundaries

- The evidence bundle is the `research/` directory in this pull request.
- Do **not** assume that `/tmp/luraph-work` or any other scratch path exists.
  The preserved evidence is in `research/artifacts/` and `research/probes/`.
- Selected raw captures, the call-stack output, decoded annotations, and
  extracted VM sources are included. Multi-gigabyte traces, duplicate tag
  variants, the modified scratch Luau runtime, Luau build files, generated
  samples, executable sample harnesses, and secrets are not included. Runtime
  pointers in raw captures are run-specific provenance, not values to hardcode.
- The implementation repository is `/workspace/github__rrprogm__lua` when that
  checkout is available. The implementation branch at the last verified
  checkpoint was `vibe/luraph-byte-parity-1cb698`, HEAD
  `6cb36fd Match recovered archive varint group order`.
- PR #1 is merged. PR #2 is temporary sample-only staging and must remain
  unchanged. PR #3 is this documentation/evidence branch and must contain only
  research material. PR #5 is the targeted draft implementation PR for verified
  obfuscator changes.
- Do not commit obfuscator changes to PR #3. Read this handoff here, then use
  the implementation branch/PR #5 for code work. Do not create a GitHub
  repository.
- The original encoder is unavailable. Do not ask for it again.
- Execute uploaded samples or dynamic probes only in scratch copies inside an
  isolated sandbox/deobfuscator environment. Never execute them directly in a
  FiveM environment.
- Do not modify the public reference clones
  `/workspace/github__caomod2077__Deobfuscator-Luraph-V15` or
  `/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator`.

## Goal and evidence rules

- Continue toward full Luraph v15.2 behavioral and protection parity, but remain
  strictly evidence-based.
- The immediate technical focus is stage 3: inner decryption, archive and
  string-pool reconstruction, the 265-byte key table, payload serialization,
  prototype construction, VM loading, and encoder randomness.
- Only change the obfuscator after the relevant format behavior is understood.
- Do not claim “100% support,” full Luraph compatibility, or byte-for-byte
  parity from deobfuscator success alone. Exact reproduction requires a byte
  comparison against the original reference sample in an isolated environment.
- Do not hardcode runtime table/proto pointers or the recovered 265 bytes as a
  general encoder key.
- The default fixed-width backend remains the default. `--numeric-vm` and
  `--reference-vm` are opt-in experimental backends.

## Start here

1. Read `research/HANDOFF.md`, `research/README.md`, and
   `research/REJECTED_APPROACHES.md`.
2. Run the portable verifiers from the repository root:

   ```bash
   PYTHONDONTWRITEBYTECODE=1 python3 research/verify_research.py
   PYTHONDONTWRITEBYTECODE=1 python3 research/verify_keygen.py
   ```

   The first verifies the older packed-buffer evidence. The second verifies the
   compact key-generation artifacts. Neither executes Lua.
3. Use `research/artifacts/keygen_construction_summary.json` for the structured
   construction runs and `research/artifacts/keygen_source_arrays.json` for the
   live generator arrays.
4. Read `research/artifacts/keygen_callstack_callstack1_62646.txt` before
   starting new analysis. It contains `FRAME` records for the PC `506` value;
   the producer still needs to be decoded. Do not start a new dynamic capture
   unless a new isolated environment and the required sample/runtime are
   explicitly available.

## Verified baseline — do not redo

### Outer and inner transforms

- Outer Speed transform: subtract `38` from each input byte, accumulate five
  base-85 digits in exact order `[4,1,0,3,2]` modulo `2^32`, and write a
  little-endian 32-bit word. The complete 305,368-byte output is preserved.
- Outer Blox transform: subtract `33`, digit order `[2,3,0,1,4]`.
- First inner layer: input-independent XOR with a standard RC4 PRGA stream
  regenerated from the captured S-box.
- Second layer: `Y2 = X2 XOR K2`; `stage2_input.bin` is exactly
  `stage1_output.bin[194:194+11684]`.
- For the preserved Speed sample, the verified stage-2 model is:

  ```text
  K2 = RC4_PRGA(S_initial, i=0, j=0)
  Y2 = X2 XOR K2
  ```

- Exact 44-byte Speed stage-2 key:

  ```text
  73bf9a1b1e6315df4c98115aa47ab895231679104a84c13ef3b3a6dd720a8f3d52581116f4efa454307e61cc
  ```

  Key SHA-256:
  `18bd077df1b9ffb8114805bb1698a1936636d632e89726c0ee626f23f5874567`.
  The hex is also preserved in `artifacts/stage2_key.txt`.
- Standard RC4 KSA was confirmed:

  ```text
  j = (j + S[i] + key[i % 44]) & 255
  swap(S[i], S[j])
  ```

- The key-generation KSA runs **265 iterations**, not 256. S index is `i & 255`;
  key index is `i % 265 + 1`.
- Key-generation register layout: `X[11]` is the 265-entry table, `X[13]=265`,
  `X[17]` is the S-box, `X[18]=j`, and `X[19]=i`, initially zero.
- Stage-2 KSA has a different layout: `X[11]=44`, `X[13]` is the key table,
  `X[17]` is the S-box, `X[18]` is the key table, `X[19]=j`, and `X[20]=i`.
  Do not carry the stage-2 `44` value into the key-generation KSA.
- A replay using the actual 265-byte table matched every observed swap:

  ```text
  replay ok True rounds 265 final j 127
  final S sha 284476d6a93ad247c1757c9be5395255c42e08c2453d660710ff0396a530ef3c
  ```

- The final 265-round S-box is preserved as
  `artifacts/keygen_265_final_s.bin`.
- Standard PRGA from that final S-box with `i=0`, `j=0` reproduces the first 32
  bytes of the known 44-byte stage-2 key. The remaining 12 bytes come from a
  separate `Pg1261` output pass; continuing the same PRGA does not reproduce
  them.

### `ur` and large-buffer transforms

```text
E_n = (15 + 133*c_n) mod 256
c_(n+1) = E_n
plain_n = cipher_n XOR E_n XOR 135
```

For the preserved 2,087-byte operation, `c0=71`, `y=135`, and the exact source
offset is `173441`. The earlier `173439` value included a two-byte prefix.

Large-buffer entries use a tag byte followed by a big-endian 7-bit varint
length, not little-endian LEB128. Large-buffer writes use independent block
transforms:

```text
state = (15 + 133*state) & 255
output_byte = input_byte ^ key ^ state ^ y
```

The general solver matched 391 of 392 write runs and produced 1,218 candidate
solutions including duplicates/equivalent representations. The formerly
unmatched offset-189/length-86 run is now resolved with `K=140`, `c0=21`,
`y=57`; an equivalent representation is `K=140`, `c0=149`, `y=185`. Its
plaintext is:

```text
Low level detected - anti-cheat may flag you. Recommend leveling up before proceeding.
```

Large entry offset `44566`, length `62522`, was recovered with `K=108`; its
pre-image hash matched.

### Archive varint state

`obfuscator/archive.py` on the implementation branch contains:

```python
STANDARD_GROUP_ORDER = None
READER_GROUP_ORDERS = {
    1: (0,),
    2: (0, 1),
    3: (0, 2, 1),
    4: (3, 1, 0, 2),
}
DEFAULT_GROUP_ORDER = "reader"
WIDE_GROUP_ORDER = READER_GROUP_ORDERS[3]
```

Verified vectors:

```text
82:     52
225:    8161
1266:   8972
8556:   c26c
62522:  83ba68
6324737: 81828304
```

Known real header `3f83ba68` decodes to length `62522`, with `data_offset=4`.
The four-byte rule is transcribed and synthetically checked, but has not been
independently validated against another known real large entry.

## Newest verified key-generation findings

### Complete table and serialization

The complete recovered table is preserved as:

- `artifacts/keygen_265_key_verified.bin` — 265 bytes
- `artifacts/keygen_265_key_verified.txt` — exact hex
- SHA-256:
  `bba3b9a7ada315bd6bf50e79d0d9835450a766d7cdcae8eed8764e37a8de4691`

The table has 512 allocated slots and numeric entries `1..265`. A same-run
targeted capture found that every first write for keys `1..265` matched this
file. The selected raw capture is preserved as
`artifacts/keygen_target_target1_61828.txt`; the compact verified summary is in
`artifacts/keygen_construction_summary.json`.

The table consists of 39 little-endian 32-bit words written through `Pg23`, 108
raw byte writes through `Pg16`, and final byte `265 = 197`.

`Pg23` word runs:

```text
entries 1..4       = 1 word
entries 82..129    = 12 words
entries 130..149   = 5 words
entries 175..222   = 12 words
entries 229..264   = 9 words
```

`Pg16` byte runs:

```text
entries 5..81      = 77 bytes
entries 150..174   = 25 bytes
entries 223..228   = 6 bytes
```

`Pg23` writes little-endian words by taking the low byte and shifting the
remaining word. For the first word:

```text
word = 0x014d9e78 = 21864056
bytes = 78 9e 4d 01
X[9] sequence = 85406, 333, 1, 0
```

Writer register roles:

- `Pg23`: `X[3]` emitted byte; `X[4]`/`X[5]` destination index; `X[9]`
  remaining shifted word; `X[10]` byte counter; `X[14]=20`.
- `Pg16`: `X[4]` destination index; `X[5]`/`X[15]` emitted byte; `X[2]`
  destination table.

The final zero writes at PC `7651` are cleanup, not changes to the recovered
KSA snapshot.

### Initial word-generation recurrence

The live arrays are preserved in `artifacts/keygen_source_arrays.json`. Each of
`o`, `L`, `K`, and `q` has 257 entries with one-based indices. The source frame
was read at PC `1780` and has 16 slots.

For the initial word-generation steps, the captured operations are equivalent
to:

```text
product = K[pg_mul] * previous_word
sum     = product + L[pg_add]
result  = sum % q[pg_mod]
```

For these word steps, `q[pg_mod] = 268435456 = 2^28`.

Exact first transition:

```text
previous_word = 167496318 = 0x09fbca7e
pg134: K=35571,  q=5, L=3
product = 5958011527578 = 0x56b3529219a
pg135: L=35565291
sum = 5958047092869 = 0x56b3747d085
pg136: q=268435456
result = 122146949 = 0x747d085
```

Next transition:

```text
previous_word = 122146949
pg141: K=854327, q=5, L=3
product = 104353436498323 = 0x5ee8ad837993
pg142: L=63579365
sum = 104353500077688 = 0x5ee8b14d9e78
pg143: q=268435456
result = 21864056 = 0x14d9e78
```

That result is serialized as the first four table bytes `78 9e 4d 01`.
Observed frame chaining:

```text
frame ...9040 outputs: 112216433, 16508204
frame ...90a0 initial: 16508204
frame ...90a0 outputs: 180547503, 167496318
frame ...9100 initial: 167496318
frame ...9100 outputs: 122146949, 21864056
```

Each frame produces two words; the second result becomes the next frame's
initial `X[5]`. The original global trace contained about 19,997 repetitions of
this pattern. It is a streaming generator, not a one-off formula for the whole
table.

`scripts/replay_frame_chain.py` now validates this initial chain offline. It
derives the first transform as `first = (35571*initial + 35565291) % 268435456`
and the second as `second = (56059189*initial + 242678882) % 268435456`, then
uses modular inversion to obtain the validation input `157896930`. Feeding each
second output into the next frame reproduces all three preserved pairs. This
input is only a checkpoint for the preserved segment, not a general encoder
seed or a complete construction algorithm. The result is preserved in
`artifacts/keygen_frame_chain_replay.json`.

**Scope warning:** do not apply the 28-bit recurrence to the entire table.
Later full-width words use a separate path.

### Later words and unresolved writer path

Entries `82..85` are `43 80 fa c6`, or `0xc6fa8043 = 3338305603`. That full
32-bit value arrives at PC `506` as varargs `(3338305603, 4)`. The first word
similarly arrives as `(21864056, 4)`.

Relevant bytecode:

```text
PC 503: NEWTABLE
PC 505: GETVARARGS
PC 506: SETLIST
```

A targeted call-stack output file was preserved as
`artifacts/keygen_callstack_callstack1_62646.txt`. It contains `FRAME` records
at saved PCs `508`, `7890`, and `870`, with `3338305603` and `4` in the relevant
register slots. The producer is still unresolved; the frame records must be
decoded rather than treated as a completed answer.

The `Pg16` final writer operation is now replayed by `scripts/replay_pg16.py`:
`raw_11` reads `vararg[1]`, increments persistent `up1`, and writes
`up2[up1] = input % 256`. All 108 preserved byte events in runs `5–81`,
`150–174`, and `223–228` match. The earlier observed operations are:

```text
PC 4409: read X[15]
PC 4412: MOD
PC 4413: write X[5]
PC 4047: read X[5]
PC 4048/4049: write destination table
```

The preserved `raw_11.txt` and clean4 state establish the final operation as
`X[2][X[4]] = X[15] % 256`, with a persistent destination index. `X[15]` is the
per-call `vararg[1]` input in the replayed writer, not an independently advancing
persistent register. The remaining unknowns are the caller supplying each byte
and the establishment of each run's initial destination index/table; do not
infer a complete recurrence from the modulus alone.

`scripts/replay_serializer.py` and `artifacts/raw9_serializer_replay.json` add
an exact writer-specific serialization replay. The raw-9/Pg23 CFG (`204:23`)
handles the 39 `[word, 4]` inputs with low-byte `% 256`, subtract, and
divide-by-256 extraction; the raw-11/Pg16 CFG (`204:16`) handles the 108
singleton byte inputs through its separately verified `up1`/`up2` write. With
a shared output table and preserved destination indices, all 147 events
reproduce entries `1..264` exactly, with zero mismatches. Entry `265` remains
uncovered. This is a serialization result only; the input-value producer,
runtime caller, and byte-for-byte parity remain unresolved.

### Nine embedded `P.X` words

The nine words are:

```text
23634
4100699878
1324781823
4190233143
1461192202
1156111803
1648071879
368595639
1371886709
```

Their little-endian serialization occupies table entries `229..264`, followed
by entry `265 = 197`. Neither the little-endian nor big-endian serialization
matches the verified 44-byte stage-2 key.

## Checklist status

- [x] Outer Speed and Blox transforms recovered and verified.
- [x] First inner RC4 layer recovered.
- [x] Preserved Speed stage-2 RC4/KSA/PRGA behavior recovered exactly.
- [x] `ur` recurrence recovered for the preserved operation.
- [x] Large-buffer block transform recovered.
- [x] Offset-189/length-86 unmatched block resolved.
- [x] Archive varint correction committed on the implementation branch as
  `6cb36fd`.
- [x] After that implementation change: 5 focused archive tests passed, 46 unit
  tests passed, all 23 regression cases passed, and all three strong matrices
  reported 23 fixtures with 0 failing checks.
- [x] Complete 265-byte table recovered and verified against all first writes.
- [x] Serialization shape identified: 39 words, 108 byte writes, final byte.
- [x] Pg23/raw-9 and Pg16/raw-11 writer replay matches all 147 preserved
  events and entries `1..264`; entry `265` and the input-value producer remain open.
- [x] Initial multiply/add/reduce word recurrence identified for the preserved
  sample.
- [x] Initial three-frame raw-IR chain replay validated with Luau truthiness;
  the derived validation input is not a general seed.
- [ ] General construction algorithm for the complete 265-byte table.
- [ ] Offline replay validated against all 265 bytes without hardcoding the
  table.
- [ ] Producer of later full-width words and the PC `506` varargs path.
- [ ] PC `1780`/`1781` handoff and selection of the two words produced by each
  frame.
- [ ] Identify the upstream `Pg16` byte producer and run initialization; the
  final writer replay is verified.
- [ ] Generalization of RC4/KSA/PRGA results to Blox and additional preserved
  samples.
- [ ] Second-stage `K2` generator beyond the preserved Speed sample.
- [ ] Per-block `K`, `y`, and `c0` generation.
- [ ] Remaining archive metadata and non-write entries.
- [ ] Larger `220,597`-byte reader buffer and its `2,609`-entry cursor table.
- [ ] Independent validation of the four-byte varint rule against another real
  large entry.
- [ ] Payload serialization, prototype construction, and VM loading.
- [ ] Encoder randomness and original identifier behavior.
- [ ] Implement only verified codec/serialization changes with focused tests.
- [ ] After future obfuscator changes, rerun all unit, regression, and strong
  parity matrices.
- [ ] Perform an isolated byte comparison before claiming parity.
- [ ] Commit verified implementation changes and update PR #5; leave PR #2 and
  PR #3 untouched by implementation work.

## Immediate next actions

1. Run both portable verifiers and confirm the preserved files are intact.
2. Analyze `artifacts/keygen_callstack_callstack1_62646.txt`; map its saved PCs
   through `artifacts/x_proto_decoded_annotated.txt` and identify the producer
   of the `(3338305603, 4)` varargs. Use `scripts/replay_serializer.py` as the
   verified Pg23/Pg16 serialization endpoint, not as proof of that producer.
3. Run `scripts/replay_frame_chain.py` to confirm the preserved initial chain,
   then extend the raw-IR replay using `artifacts/keygen_source_arrays.json` and
   the recurrence in `artifacts/keygen_construction_summary.json`.
4. Validate any extended replay against all 265 bytes in
   `artifacts/keygen_265_key_verified.bin`. Do not hardcode the table or treat
   the derived validation input as a general seed.
5. Decode the PC `1780`/`1781` handoff using the preserved raw source dumps,
   frame/array data, and annotated proto: which of the two words produced by
   each frame is serialized, how the nested `R` destination is selected, and
   how temporary `(word, 4)` tables are consumed by `Pg23`.
6. Identify the caller supplying each `Pg16` `vararg[1]` byte and each run's
   initial destination index/table. `replay_pg16.py` verifies the final writer
   operation and all 108 events; the upstream producer remains open.
7. Generalize only after the preserved Speed replay is exact. Then compare
   against Blox and other preserved samples.
8. Only after verified format behavior is understood, implement focused
   obfuscator changes on the implementation branch/PR #5 and add focused tests.

## Rejected approaches — do not retry

- Do not use the old little-endian archive parser as authoritative.
- Do not assume raw LZ4, PCG32/Roblox `Random`, or a simple LCG explains the
  keystreams.
- Do not treat live-versus-dump XOR deltas as the payload key; that comparison
  is contaminated by deobfuscator restoration.
- Do not retry the harness-specific `LPH_CRASH` anti-devirtualization branch.
- Encrypted `loadstring` dispatch and approximate state-machine dispatch were
  tested, broke both deobfuscators, and were reverted.
- Luau debug hooks are unavailable in the inspected build; use `debug.info` or
  a deliberately reconstructed scratch debug extension.
- Do not repeatedly attempt the same incomplete `--lift 28`
  devirtualization.
- Do not repeat the old unchanged K2/RC4 searches. The recovered initial S-box
  and exact 44-byte Speed key are a different, exact target.
- Do not use `iso3_proto_table_7fields.lua` as Luraph ground truth; it is this
  project's own output and only proves self-consistency.
- Do not use stock `vmmap.handler_map` unchanged for these dispatchers;
  `/tmp/luraph-work/interpreter_handlers.json` was an incorrect fallback
  grouping and is not included here.
- Do not walk VM instructions linearly without following mode transitions.
- Do not treat `raw_*.txt` as execution-order or static ground truth.
- Do not hardcode runtime pointers or treat saved PCs as exact instructions.
- Do not filter construction traces only by 512-slot tables; early writes were
  missed because the table grows through multiple sizes.
- Do not select a local `X` frame without checking its active source range.
- Do not search again expecting the key bytes as a direct contiguous
  `BUFREAD8`/`ALLREAD8` sequence; construction is through VM table operations.
- Do not assume the earlier `Pg806–814` 32-byte output table is the 44-byte KSA
  key itself.
- Do not broadly widen table tracing or repeat the previous broad signature,
  SETLIST, pack, clone/move, or rawseti filters. They missed the prefix or
  produced unrelated tables.

## Verification and delivery

For research changes, run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_research.py
PYTHONDONTWRITEBYTECODE=1 python3 research/verify_keygen.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/replay_pg16.py
PYTHONDONTWRITEBYTECODE=1 python3 research/scripts/active/parse_archive_headers.py
```

For implementation changes on the implementation branch, use the available
Luau and public-deobfuscator environment and run:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_archive -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p 'test_*.py'
python3 tests/regression.py
python3 tests/strong_parity.py --workers 4
python3 tests/strong_parity.py --numeric-vm --workers 4
python3 tests/strong_parity.py --no-luraph-outer --workers 4
```

Do not assume the old `/tmp` Luau paths exist. Stage files by explicit path;
never use `git add -A` or `git add .`. Do not commit bulk traces, generated
samples, Luau build files, embedded sample harnesses, credentials, or secrets.
Use `gh` for GitHub operations. Update PR #5 in place for verified implementation
delivery; keep PR #3 documentation/artifact-only and leave PR #2 unchanged.

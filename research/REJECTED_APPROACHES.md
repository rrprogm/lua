# Rejected and superseded approaches

This file records dead ends so they are not repeated. “Rejected” means the
approach did not produce useful evidence or broke compatibility; it does not
mean the underlying observation was useless.

## Instrumentation and anti-tamper probes

- Injecting `__fnprobe` into all 195 functions caused:
  `Script:3: invalid argument #1 to 'create' (size out of range)` and produced no
  useful `FN` records.
- Adding whitespace-only newlines before all 195 function definitions triggered:
  `-- run status: Luraph anti-tamper triggered in the main thread (run stopped)`.
- Enabling `devirt = true` and mapping `E.__PF`/`E.__PFAC` did not identify the
  large-buffer writer. Recursive root-function mapping found root handlers but
  not the large-buffer VM closure.
- A large-only `ur` probe initially logged buffer622 because any argument
  referenced buffer620. Checking output argument 5 correctly produced `UR 0`;
  `ur` does not produce buffer620.
- Harness-specific anti-devirtualization crash
  `if __PID then error("LPH_CRASH") end` made both public deobfuscators fail and
  was explicitly rejected. It was removed; do not restore it.
- Luau debug hooks are unavailable in the inspected build:
  `/tmp/check_debug.lua` printed `nil nil nil`; `debug.sethook`,
  `debug.getinfo`, and `debug.getlocal` were unavailable. Hook attempts caused
  script errors and devirtualization failure. Use `debug.info` instead.
- A naive `string.byte` wrapper returned only two values and changed the return
  count, causing `invalid argument #2 to 'char' (number expected, got nil)`.
  `table.pack`/`table.unpack` fixed the return-count issue. Long-string tracing
  later produced `SEV 0`; the cipher source is buffer-based.
- The `Dj` dispatcher opcode probe initially produced
  `Script:3: attempt to compare nil <= number`; moving probes before assignments
  fixed syntax but produced `OPS 0`. Stage two does not use `Dj`; do not retry it
  as the stage-two dispatcher.

## Incorrect cipher and container models

- Standard RC4 using the captured first S-box did not explain the second region:
  `find C32 in K1 -1`. PRGA from that S-box with `i=j=0` matches K1 but has
  `find C32 -1`.
- K2 is not a later slice of the first RC4 stream. Searching the first 20,000,000
  bytes generated from S-box 1 produced `find target -1` and `find first word -1`.
- Simple recurrence brute force on the large-buffer XOR delta is not useful for
  the 134498 region because its delta is constant `0xf9`; other regions need
  independent analysis.
- Simple buffer decoding assumptions—128-bias, addition, subtraction, XOR, and
  NOT relations—produced only random-match rates.
- LCG seed brute force over modulus 65536 and 65535, low/high key byte,
  before/after state update, and subtraction/addition/XOR differences found zero
  matches. Varint/fixed-width matching produced only trivial all-zero matches.
- PCG32 and Roblox `Random` were not the source of the recovered payload
  keystreams: logging produced only 19 `RWORD` and 2 `RNEW` records.
- Raw LZ4 decompression failed on `b13`, `f12`, `X1`, `Y1`, `b02`, and `b14` with
  bad offsets. It is not raw LZ4 at offset zero; do not infer LZ4 from the fills.
- LCG32, LCG16 low/high halves, xorshift32, and `(s*257+101) % 65536` / `% 65535`
  variants were tested on K1/K2 with low/high/xor output, before/after update,
  and event/offset/buffer K, c0, and interleaved sequences. No hits were found.
- VM S-box scans of `X`, `R`, `o`, `K`, `D`, `q`, `n`, `J`, `z`, and nested tables
  found no 256-byte permutation S-box (`VMSBOX 0` in shallow and nested scans).
- Capturing decrypted chunks through `loadstring` produced `NEWCHUNKS` empty. The
  sample executes VM data through its own decoder/VM rather than the hooked
  `loadstring` path.
- The assumption that the 220,597-byte buffer came from a large
  `buffer.fromstring` input was disproved: capture showed `CREATE 220597`, not
  `FROM 220597`. It is allocated with `buffer.create`.
- The earlier archive parser used little-endian LEB128. Header lengths actually
  use big-endian 7-bit varint groups. Do not trust the old header candidates in
  `archive_gaps.out`; use the corrected parser and report.
- Do not choose an arbitrary plaintext for the three two-byte archive runs at
  offsets `34859`, `38050`, and `152969`: each has multiple hash-valid
  candidates. `archive_record_map.json` preserves all candidate hashes and
  leaves their parameters unselected.
- Do not treat first occurrence of bytes `17..32` as proven field boundaries,
  or scan only after the `81 0a 29` marker. The verified invariant scans the
  complete decrypted record from offset `0`; it remains structural evidence,
  not a prototype parser.
- The aligned first-`0x84` boundary does not make the preceding four-byte
  groups stock Luau instructions or a count-prefixed array. Only 84 of the 193
  groups in the independent `ur` record have known stock opcodes; retain the
  boundary as an alignment result and leave the field semantics open.
- Do not accept every canonical `0x3f`/`0xb8` header candidate as a real entry.
  The non-write report uses unique exact gap chains and independently checks
  plaintext hashes/reference strings; unresolved candidates remain unresolved.
- The reduced non-write solution `(c0, t)` does not recover the original `K` or
  `y`. `K=t, y=0` is only an equivalent verified representation, and blocks
  shorter than four bytes remain underdetermined.
- A raw scan of canonical headers produces many accidental matches. Do not
  promote that raw list: the contiguous artifact accepts only one unambiguous
  reference-corroborated plaintext per entry, exact chain continuity, and zero
  interval overlaps. The expanded-string artifact uses a separate, stricter
  acceptance rule: one printable plaintext, exact transform replay,
  independent reference/buffer corroboration, unique plaintexts, and zero
  interval overlaps. Ambiguous candidates remain excluded; 19,099 bytes are
  still unclassified after that accepted map.
- A possible `(K, c0)` pair-stream lead was rejected. Searching a roughly
  305 KB preserved buffer for adjacent byte pairs produced many chance hits;
  pair positions were not ordered and did not establish an encoder stream.
  Do not treat pair membership in a large buffer as parameter-generation
  evidence.

## VM/prototype and comparison dead ends

- `raw27` is not the target payload prototype: `--raw 27` produced 417,370 bytes
  and 761 lines, starting with `-- proto 27 entry 138:17`, with modes `138`,
  `251`, `127`, and `120`, not mode `52`.
- `--lift 28` failed with `WalkIncomplete: refusing partial devirtualization` and
  six unresolved VM states (including mode `52` table/OpaqueFn states). Use
  raw/overlay inspection instead of repeatedly attempting the same lift.
- Live-versus-dump XOR delta is not the payload cipher. Proto 23 dumped arrays
  and live arrays differ at many slots; `407/507` slots had a unanimous XOR delta
  across four arrays, but this is contaminated by the deobfuscator's
  array-restoration/scrambling pass. The delta does not match K2.
- Byte-for-byte reproduction from the supplied deobfuscated output alone is not
  possible. The recovered source contains deobfuscator scaffolding and inferred
  identifiers such as `Players`, `ReplicatedStorage`, and
  `virtualInputManager`; original identifiers and encoder randomness are not
  recoverable from that pair alone.
- Do not promote the scratch full-VM terminal paths or their output pairs to
  runtime ground truth while raw-5's `up3` and other helper call values are
  unmodeled. The standalone mode-52/mode-209 block replays are valid only for
  their explicitly supplied inputs; they do not validate the terminal caller,
  the PC-506 producer, or byte-for-byte parity.
- Do not treat the PC-coordinate saved-PC reading as a universal mapping or
  infer the contents of `U7`, `U8`, `U31`, and `R11` from the captured pair.
  These `U` names are annotated proto upvalue slots, not raw-CFG symbolic
  `upN` box aliases. `artifacts/keygen_pc506_caller.json` verifies the static call-site dataflow
  and SETLIST corroboration only; the runtime table initialization and original
  value generator remain open.

## Obfuscator implementations that were reverted

- Encrypted dispatch using `loadstring` and maker wrappers passed all 23 runtime
  fixtures, but both deobfuscators failed. caomod2077 reported
  `attempt to index nil with 'Checksum'`; larpcorrupt's restored program did not
  run. The change was reverted.
- Approximate state-machine dispatch obfuscation passed all 24 tested runtime
  programs, but both deobfuscators failed with the same recovery signature as the
  `loadstring` approach. It was reverted.
- The maximum-settings anti-devirtualization mode must not add a
  harness-specific crash branch. The accepted approach adds only register
  prologue noise in both program VM makers while retaining deobfuscator
  compatibility.

## Trace and tooling limitations

- `/usr/bin/time` is unavailable in the sandbox (`/usr/bin/bash: line 16:
  /usr/bin/time: No such file or directory`). Run Luau directly instead.
- `instr41/trace.out` hit the 600,000-event cap; later events may be incomplete.
  Do not treat it as a complete trace. Use the compact captures and the later
  unified trace results documented in `HANDOFF.md`.
- Initial `instr54` harness patch attempts failed with
  `Expected identifier when parsing expression, got 'return'` because a bare
  `return` was inserted before existing statements and because of invalid
  `... == "R"` syntax. Those patch mistakes were fixed; do not repeat them.

## Latest key-generation capture limitations

- Broad prefix-signature captures selected unrelated tables because
  `key=1,value=120` was not specific enough. Candidate-based traces also matched
  false positives such as 136-slot register tables.
- Filtering construction traces only by 512-slot tables missed early writes:
  the key table grows through 64, 128, 256, and 512 slots. The successful
  approach was resize tracing followed by unique target-table selection.
- Narrow SETLIST, `table.pack`, `table.clone`/`table.move`, and candidate
  `lua_rawseti` traces did not recover the prefix. They were filtered attempts,
  not proof that every possible C bulk path is excluded; do not repeat the same
  filters unchanged.
- Selected raw scratch captures are included in this research PR, but
  multi-gigabyte traces and the modified Luau runtime are not. A future session
  must not assume `/tmp/luraph-work` exists. Use the preserved artifacts and
  `verify_keygen.py` for offline work.
- The interrupted targeted call-stack run left an output file for the PC `506`
  value `3338305603`; it is preserved as
  `artifacts/keygen_callstack_callstack1_62646.txt`. It contains `FRAME`
  records, but the producer remains unresolved and must be decoded rather than
  treated as a completed answer.

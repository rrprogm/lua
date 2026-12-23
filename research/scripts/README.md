# Research scripts

`active/` contains scripts retained as research provenance and possible starting
points. `rejected/` contains experiments that were superseded, failed, or based
on an incorrect assumption. A file being present does not mean its conclusion is
valid; read [../REJECTED_APPROACHES.md](../REJECTED_APPROACHES.md) first.

Most original scripts expect the scratch layout `/tmp/luraph-work` and may refer
to these external clones:

```text
/workspace/github__caomod2077__Deobfuscator-Luraph-V15
/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator
```

They are not self-contained regression tests. In particular, do not run the
rejected archive parser as a source of truth: its little-endian varint decoding
was wrong. Use `active/parse_archive_headers.py` and
`artifacts/archive_headers_corrected.txt` instead.

For a portable check of the preserved evidence, run from the repository root:

```bash
python3 research/verify_research.py
python3 research/scripts/active/parse_archive_headers.py
```

The second command prints the corrected header candidates and gaps; it does not
execute Lua or modify artifacts. For the optional second-sample static check,
run `active/verify_blox_outer.py` with the caomod2077 `Blox Fruit.lua` path; it
also does not execute Lua or modify artifacts.

# Reference corpus

`tests/corpus_manifest.json` is the authoritative metadata-only inventory for the
preserved original/recovered sample pairs. It records logical clone names,
relative paths, byte sizes, and SHA-256 hashes without committing sample contents.

All original samples in the manifest declare **Luraph Obfuscator v15.0**. They
are evidence for the outer framing and VM investigation, not proof of v15.2
compatibility. v14 samples and recovered-only files are excluded from the pair
matrix.

Run the manifest checks with:

```bash
python3 -m unittest tests.test_corpus -v
```

Set `CAOMOD2077_ROOT` and `LARPCORRUPT_ROOT` to override the reference clone
locations. Missing clones are skipped; present files are checked against every
recorded size and hash.

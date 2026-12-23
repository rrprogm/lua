import hashlib
import json
import os
import re
import unittest
from pathlib import Path


MANIFEST = Path(__file__).with_name("corpus_manifest.json")


class CorpusTests(unittest.TestCase):
    def test_manifest_metadata(self):
        manifest = json.loads(MANIFEST.read_text())
        self.assertEqual(manifest["schema"], 1)
        identifiers = set()
        for sample in manifest["samples"]:
            self.assertNotIn(sample["id"], identifiers)
            identifiers.add(sample["id"])
            self.assertEqual(sample["version"], "15.0")
            for kind in ("original", "recovered"):
                item = sample[kind]
                self.assertIn(item["root"], manifest["roots"])
                self.assertGreater(item["size"], 0)
                self.assertRegex(item["sha256"], re.compile(r"^[0-9a-f]{64}$"))
        self.assertEqual(len(identifiers), 9)

    def test_present_reference_files_match_manifest(self):
        roots = {
            "caomod2077": Path(os.environ.get("CAOMOD2077_ROOT", "/workspace/github__caomod2077__Deobfuscator-Luraph-V15")),
            "larpcorrupt": Path(os.environ.get("LARPCORRUPT_ROOT", "/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator")),
        }
        manifest = json.loads(MANIFEST.read_text())
        checked = 0
        for sample in manifest["samples"]:
            for kind in ("original", "recovered"):
                item = sample[kind]
                path = roots[item["root"]] / item["path"]
                if not path.is_file():
                    continue
                data = path.read_bytes()
                self.assertEqual(len(data), item["size"], str(path))
                self.assertEqual(hashlib.sha256(data).hexdigest(), item["sha256"], str(path))
                checked += 1
        if not checked:
            self.skipTest("reference clones are not present")


if __name__ == "__main__":
    unittest.main()

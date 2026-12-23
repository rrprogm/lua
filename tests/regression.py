#!/usr/bin/env python3
"""Run every source fixture through Luau and both public deobfuscators."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("cases", nargs="*", type=Path)
    args = parser.parse_args()
    cases = args.cases or sorted((HERE / "cases").glob("*.lua"))
    failures = []
    for case in cases:
        case = case.resolve()
        print("===== %s =====" % case.name, flush=True)
        result = subprocess.run(
            [sys.executable, str(HERE / "roundtrip.py"), str(case)],
            cwd=HERE.parent,
            env=os.environ.copy(),
        )
        if result.returncode:
            failures.append(case.name)
    if failures:
        print("failed: %s" % ", ".join(failures), file=sys.stderr)
        return 1
    print("all %d regression cases passed" % len(cases))
    return 0


if __name__ == "__main__":
    sys.exit(main())

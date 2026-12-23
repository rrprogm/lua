import os
from pathlib import Path
import subprocess
import sys
import tempfile

repo = Path('/workspace/github__rrprogm__lua')
sys.path.insert(0, str(repo))
from obfuscator.compiler import compile_file
from obfuscator.emitter_v2 import emit_program

luau = os.environ['LUAU_BIN']
ast = os.environ['LUAU_AST']
failures = []
with tempfile.TemporaryDirectory(prefix='strong-runtime-') as tmp:
    for case in sorted((repo / 'tests/cases').glob('*.lua')):
        program = compile_file(str(case), ast)
        output = emit_program(program, anti_devirt=True)
        obf = Path(tmp) / case.name
        obf.write_text(output)
        original = subprocess.run([luau, str(case)], capture_output=True, text=True, timeout=30)
        produced = subprocess.run([luau, str(obf)], capture_output=True, text=True, timeout=30)
        same = original.returncode == produced.returncode and original.stdout == produced.stdout
        print(case.name, 'PASS' if same and produced.returncode == 0 else 'FAIL', flush=True)
        if not same or produced.returncode != 0:
            failures.append((case.name, original.returncode, produced.returncode, produced.stderr[-500:]))
if failures:
    print(failures, file=sys.stderr)
    raise SystemExit(1)
print('all strong-mode runtime cases passed')

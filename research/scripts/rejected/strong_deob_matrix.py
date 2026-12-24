import concurrent.futures
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

repo = Path('/workspace/github__rrprogm__lua')
sys.path.insert(0, str(repo))
from obfuscator.compiler import compile_file
from obfuscator.emitter_v2 import emit_program

root = Path('/tmp/luraph-work/strong_cases')
root.mkdir(exist_ok=True)
larp = Path('/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator')
cao = Path('/workspace/github__caomod2077__Deobfuscator-Luraph-V15')
ast = os.environ['LUAU_AST']
for case in sorted((repo / 'tests/cases').glob('*.lua')):
    program = compile_file(str(case), ast)
    (root / case.name).write_text(emit_program(program, anti_devirt=True))

def run(item):
    source, tool = item
    name = source.name
    output = root / (name + '.' + tool + '.out')
    log = root / (name + '.' + tool + '.log')
    output.unlink(missing_ok=True)
    if tool == 'larp':
        cmd = ['python3', str(larp / 'Deobfuscator/deobf/deob.py'), str(source), '-o', str(output), '--obfuscator', 'luraph_v15']
        cwd = larp / 'Deobfuscator/deobf'
        env = os.environ.copy(); env['DEVIRT_LOADERS'] = '1'; timeout = 45
    else:
        cmd = ['node', str(cao / 'deob.js'), str(source), '-o', str(output), '--timeout', '30']
        cwd = cao; env = os.environ.copy(); timeout = 45
    started = time.time()
    try:
        result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        rc = result.returncode; text = (result.stdout or '') + (result.stderr or '')
    except subprocess.TimeoutExpired as exc:
        rc = 124; text = str(exc.stdout or '') + str(exc.stderr or '') + '\nTIMEOUT'
    log.write_text(text)
    recovered = output.read_text(errors='replace') if output.exists() else ''
    combined = text + '\n' + recovered
    markers = [m for m in ('LPH_CRASH', 'VMCrash', 'devirtualization failed', 'script error', 'devirt:', 'Unsupported:', 'WalkIncomplete') if m in combined]
    comment_only = bool(recovered) and all(line.lstrip().startswith('--') or not line.strip() for line in recovered.splitlines())
    return name, tool, rc, output.stat().st_size if output.exists() else 0, comment_only, markers

items = [(source, tool) for source in sorted(root.glob('*.lua')) for tool in ('larp', 'cao')]
results = []
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    for result in pool.map(run, items):
        results.append(result)
        print(result, flush=True)
for tool in ('larp', 'cao'):
    subset = [r for r in results if r[1] == tool]
    print('SUMMARY', tool, 'cases=', len(subset), 'comment_only=', sum(r[4] for r in subset), 'nonzero=', sum(r[2] != 0 for r in subset), 'no_output=', sum(r[3] == 0 for r in subset))

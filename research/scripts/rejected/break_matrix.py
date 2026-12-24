import concurrent.futures
import os
from pathlib import Path
import subprocess
import time

ROOT = Path('/tmp/luraph-work')
inputs = {
    'luraph_0f123': ROOT / 'samples/0f123e49ec3e3ea2.lua',
    'luraph_108109': ROOT / 'samples/1081092dd6e8c28f.lua',
    'luraph_0dc6c0': ROOT / 'samples/0dc6c0f61cb0fac7.lua',
    'ours_max': ROOT / 'verify_123_obfuscated_one_line.lua',
}
larp = Path('/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator')
cao = Path('/workspace/github__caomod2077__Deobfuscator-Luraph-V15')
markers = ('devirt:', 'Unsupported:', 'WalkIncomplete', 'LPH_CRASH', 'deobf loader error', 'Traceback', 'error("devirt:')

def run(item):
    name, tool = item
    source = inputs[name]
    started = time.time()
    if tool == 'larp':
        output = ROOT / ('break_' + name + '_larp.lua')
        log = ROOT / ('break_' + name + '_larp.log')
        cmd = ['python3', str(larp / 'Deobfuscator/deobf/deob.py'), str(source), '-o', str(output), '--obfuscator', 'luraph_v15']
        cwd = larp / 'Deobfuscator/deobf'
        env = os.environ.copy()
        env['DEVIRT_LOADERS'] = '1'
        timeout = 180
    else:
        output = ROOT / ('break_' + name + '_cao.lua')
        log = ROOT / ('break_' + name + '_cao.log')
        cmd = ['node', str(cao / 'deob.js'), str(source), '-o', str(output), '--timeout', '120']
        cwd = cao
        env = os.environ.copy()
        timeout = 150
    try:
        result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, timeout=timeout)
        rc = result.returncode
        log.write_text((result.stdout or '') + (result.stderr or ''))
        error = None
    except subprocess.TimeoutExpired as exc:
        rc = 124
        stdout = exc.stdout or ''
        stderr = exc.stderr or ''
        if isinstance(stdout, bytes): stdout = stdout.decode('latin-1', 'replace')
        if isinstance(stderr, bytes): stderr = stderr.decode('latin-1', 'replace')
        log.write_text(stdout + stderr + '\nTIMEOUT\n')
        error = 'timeout'
    text = log.read_text(errors='replace')
    recovered = output.read_text(errors='replace') if output.exists() else ''
    combined = text + '\n' + recovered
    found = [m for m in markers if m in combined]
    return {
        'name': name, 'tool': tool, 'rc': rc, 'seconds': round(time.time() - started, 1),
        'output_exists': output.exists(), 'output_bytes': output.stat().st_size if output.exists() else 0,
        'markers': found, 'error': error, 'recovered_prefix': recovered[:180].replace('\n', '\\n'),
        'log': str(log), 'output': str(output),
    }

items = [(name, tool) for name in inputs for tool in ('larp', 'cao')]
results = []
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    futures = [pool.submit(run, item) for item in items]
    for future in concurrent.futures.as_completed(futures):
        result = future.result()
        results.append(result)
        print('%s %-5s rc=%s %.1fs bytes=%s markers=%s' % (
            result['name'], result['tool'], result['rc'], result['seconds'],
            result['output_bytes'], ','.join(result['markers']) or 'none'), flush=True)
results.sort(key=lambda r: (r['name'], r['tool']))
(ROOT / 'break_matrix_results.txt').write_text('\n'.join(str(r) for r in results))
print('\nSUMMARY')
for r in results:
    print('%-14s %-5s rc=%-3s bytes=%-7s markers=%s prefix=%s' % (
        r['name'], r['tool'], r['rc'], r['output_bytes'], ','.join(r['markers']) or 'none', r['recovered_prefix']))

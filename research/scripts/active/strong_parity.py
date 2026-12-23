import os, sys, subprocess, tempfile, concurrent.futures
ROOT = '/workspace/github__rrprogm__lua'
sys.path.insert(0, ROOT)
from obfuscator.compiler import compile_file
from obfuscator.emitter_v2 import emit_program

LUAU = '/tmp/luraph-work/luau-src/build/luau'
AST = '/tmp/luraph-work/luau-src/build/luau-ast'
LARP = '/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator'
CAO = '/workspace/github__caomod2077__Deobfuscator-Luraph-V15'
CASES = sys.argv[1:] or sorted(f for f in os.listdir(ROOT + '/tests/cases') if f.endswith('.lua'))

MARKERS = ('devirt:', 'Unsupported:', 'WalkIncomplete')

def sh(cmd, cwd=None, timeout=300):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)

def run_one(case):
    path = ROOT + '/tests/cases/' + case
    tmp = tempfile.mkdtemp(prefix='strong-parity-')
    obf = tmp + '/obfuscated.lua'
    program = compile_file(path, AST)
    src = emit_program(program, anti_devirt=True)
    open(obf, 'w').write(src)
    original = sh([LUAU, path])
    produced = sh([LUAU, obf])
    res = {'case': case, 'runtime': produced.returncode == 0 and produced.stdout == original.stdout and original.returncode == 0}
    res['runtime_detail'] = (produced.returncode, produced.stdout[:120], produced.stderr[-300:])
    for name, cmd, cwd in (
        ('larp', [sys.executable, LARP + '/Deobfuscator/deobf/deob.py', obf, '-o', tmp + '/larp.lua', '--obfuscator', 'luraph_v15'], LARP + '/Deobfuscator/deobf'),
        ('cao', ['node', CAO + '/deob.js', obf, '-o', tmp + '/cao.lua', '--timeout', '120'], CAO),
    ):
        try:
            r = sh(cmd, cwd=cwd)
        except subprocess.TimeoutExpired:
            res[name] = 'TIMEOUT'
            continue
        out = tmp + '/' + name + '.lua'
        if r.returncode != 0 or not os.path.exists(out):
            res[name] = 'rc=%d no-output %s' % (r.returncode, (r.stderr or r.stdout)[-200:])
            continue
        text = open(out).read()
        if any(m in text for m in MARKERS):
            res[name] = 'recovery-error'
            continue
        if not text.strip() or all(l.strip().startswith('--') or not l.strip() for l in text.splitlines()):
            res[name] = 'comment-only(%d bytes)' % len(text)
            continue
        try:
            dec = sh([LUAU, out], timeout=30)
        except subprocess.TimeoutExpired:
            res[name] = 'deob-run-timeout'
            continue
        res[name] = 'runs-match' if (dec.returncode == 0 and dec.stdout == original.stdout) else 'run-mismatch rc=%d out=%r err=%r' % (dec.returncode, dec.stdout[:120], dec.stderr[-200:])
    return res

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    results = list(pool.map(run_one, CASES))
for r in results:
    print(r['case'], '| runtime:', 'PASS' if r['runtime'] else r['runtime_detail'], '| larp:', r.get('larp'), '| cao:', r.get('cao'))
def good(r, k):
    return r['runtime'] if k == 'runtime' else r.get(k) == 'runs-match'
for k in ('runtime', 'larp', 'cao'):
    print('SUMMARY', k, sum(1 for r in results if good(r, k)), 'of', len(results))

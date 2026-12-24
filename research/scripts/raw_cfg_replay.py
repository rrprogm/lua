import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

class Packed(dict):
    pass

class RawFailure(Exception):
    pass

def lnot(x):
    return not truth(x)

def truth(x):
    return x is not None and x is not False

def ldiv(a, b):
    x = a / b
    return int(x) if isinstance(x, float) and x.is_integer() else x

def band(a, b):
    return (int(a) & int(b)) & 0xffffffff

def bxor(a, b):
    return (int(a) ^ int(b)) & 0xffffffff

def rshift(a, b):
    return (int(a) & 0xffffffff) >> int(b)

def tget(t, key):
    if t is None:
        raise RawFailure(f'index nil with {key!r}')
    if isinstance(t, (list, tuple)):
        if key == 'tail':
            return list(t)
        if isinstance(key, int):
            return t[key - 1] if 1 <= key <= len(t) else None
    if isinstance(t, dict):
        if key == 'tail':
            return t.get('tail', [])
        return t.get(key)
    raise RawFailure(f'index {type(t).__name__} with {key!r}')

def tset(t, key, value):
    if not isinstance(t, dict):
        raise RawFailure(f'set index on {type(t).__name__}')
    if key == 'tail':
        if isinstance(value, (list, tuple)):
            t['tail'] = list(value)
            for i, v in enumerate(value, 1):
                t[i] = v
        else:
            t['tail'] = value
    else:
        t[key] = value

def llen(t):
    if t is None:
        raise RawFailure('len nil')
    if isinstance(t, (str, list, tuple)):
        return len(t)
    if isinstance(t, dict):
        if 'tail' in t:
            return len(t['tail'])
        nums = [k for k in t if isinstance(k, int)]
        return max(nums) if nums else 0
    raise RawFailure(f'len {type(t).__name__}')

def string_byte(s, first=1, last=None):
    if not isinstance(s, (str, bytes)):
        raise RawFailure(f'string.byte on {type(s).__name__}')
    data = s.encode('latin1') if isinstance(s, str) else s
    n = len(data)
    if last is None:
        last = first
    if first < 0:
        first = n + first + 1
    if last < 0:
        last = n + last + 1
    return [data[i - 1] for i in range(first, last + 1) if 1 <= i <= n]

def pack(*args):
    if len(args) == 1 and isinstance(args[0], (list, tuple)):
        return list(args[0])
    return list(args)

class RawCFG:
    def __init__(self, number, jump_reg, vararg=None, initial=None):
        self.number = number
        self.jump_reg = jump_reg
        self.blocks = {}
        current = None
        for line in (ROOT / f'research/probes/raw_{number}.txt').read_text().splitlines():
            m = re.match(r'\[(\d+):(\d+) d\d+\]', line)
            if m:
                key = (int(m.group(1)), int(m.group(2)))
                current = {'key': key, 'ops': [], 'edges': [], 'branch': None, 'return': False}
                self.blocks.setdefault(key, []).append(current)
                continue
            if current is None:
                continue
            text = line.strip()
            if not text:
                continue
            if text.startswith('if '):
                current['branch'] = text[3:-5].strip()
            elif text.startswith('->'):
                edge = re.match(r'->\s*(\d+):(\d+)', text)
                target = (int(edge.group(1)), int(edge.group(2)))
                if target not in current['edges']:
                    current['edges'].append(target)
            elif text in ('then', 'else', 'end'):
                pass
            elif text.startswith('return'):
                current['return'] = True
                current['return_text'] = text
            else:
                current['ops'].append(text)
        self.R = {i: None for i in range(100)}
        self.U = {i: None for i in range(100)}
        self.V = list(vararg if isinstance(vararg, (list, tuple)) else ([vararg] if vararg is not None else []))
        self.T = {}
        self.mode = None
        self.pc = None
        self.path = []
        self.calls = []
        self.log = []
        if initial:
            for k, v in initial.items():
                if k.startswith('r'):
                    self.R[int(k[1:])] = v
                elif k.startswith('up'):
                    self.U[int(k[2:])] = v
                elif k.startswith('V'):
                    self.V[int(k[1:])] = v

    def expr(self, text):
        text = text.strip()
        # Rewrite innermost register table accesses before bare registers.
        def reg_index(match):
            base, key = match.groups()
            if key == '1...':
                key = '"tail"'
            return f'tget(R[{base}],{key})'
        def up_index(match):
            base, key = match.groups()
            if key == '1...':
                key = '"tail"'
            return f'tget(U[{base}],{key})'
        previous = None
        while previous != text:
            previous = text
            text = re.sub(r'\br(\d+)\[([^\[\]]+)\]', reg_index, text)
            text = re.sub(r'\bup(\d+)\[([^\[\]]+)\]', up_index, text)
        text = re.sub(r'\br(\d+)\b', r'R[\1]', text)
        text = re.sub(r'\bup(\d+)\b', r'U[\1]', text)
        text = re.sub(r'\bvararg\[(\d+)\]', r'V[\1-1]', text)
        text = re.sub(r'\bT([A-Za-z0-9_]+)\[(\d+)\]', r'Tget("T\1",\2)', text)
        text = re.sub(r'\bT([A-Za-z0-9_]+)\[1\.\.\.\]', r'Tget("T\1","tail")', text)
        text = text.replace('CompareEq', '==').replace('CompareNe', '!=')
        text = text.replace('CompareLe', '<=').replace('CompareGe', '>=')
        text = text.replace('CompareLt', '<').replace('CompareGt', '>')
        text = re.sub(r'\bAdd\b', '+', text)
        text = re.sub(r'\bSub\b', '-', text)
        text = re.sub(r'\bMul\b', '*', text)
        text = re.sub(r'\bDiv\b', '/', text)
        text = re.sub(r'\bMod\b', '%', text)
        text = re.sub(r'\bNot\s+([A-Za-z0-9_\[\]]+)', r'lnot(\1)', text)
        text = re.sub(r'\bLen\s+([A-Za-z0-9_\[\]]+)', r'llen(\1)', text)
        text = text.replace('bit32.band', 'band').replace('bit32.bxor', 'bxor').replace('bit32.rshift', 'rshift')
        text = text.replace('string.byte', 'string_byte')
        text = text.replace('buffer.create', 'buffer_create').replace('buffer.readu8', 'buffer_readu8').replace('buffer.writeu8', 'buffer_writeu8').replace('buffer.len', 'buffer_len')
        text = re.sub(r'\btrue\b', 'True', text)
        text = re.sub(r'\bfalse\b', 'False', text)
        text = re.sub(r'\bnil\b', 'None', text)
        # Lua division is integral for the preserved exact-division paths.
        text = re.sub(r'(/)(?=\s*\d)', r' / ', text)
        env = {
            'R': self.R, 'U': self.U, 'V': self.V, 'Tget': lambda name, key: tget(self.T.get(name), key),
            'tget': tget, 'lnot': lnot, 'llen': llen, 'band': band, 'bxor': bxor, 'rshift': rshift,
            'string_byte': string_byte, 'pack': pack, 'buffer_create': lambda n: {'buffer': n, 'data': []},
            'buffer_readu8': lambda b, i: b['data'][i - 1], 'buffer_writeu8': lambda b, i, v: b['data'].__setitem__(i - 1, v),
            'buffer_len': llen,
        }
        # Use integer division for exact raw Div operations.
        if '/' in text:
            text = text.replace('/', '/')
        try:
            return eval(text, env)
        except Exception as e:
            raise RawFailure(f'expr {text!r} from {text!r}: {e}')

    def assign(self, target, value):
        target = target.strip()
        m = re.fullmatch(r'r(\d+)', target)
        if m:
            self.R[int(m.group(1))] = value
            return
        m = re.fullmatch(r'up(\d+)', target)
        if m:
            self.U[int(m.group(2 - 1))] = value
            return
        m = re.fullmatch(r'(r\d+|up\d+)\[(.+)\]', target)
        if m:
            base, key = m.groups()
            if base.startswith('r'):
                table = self.R[int(base[1:])]
            else:
                table = self.U[int(base[2:])]
            if key == '1...':
                key = 'tail'
            else:
                key = self.expr(key)
            tset(table, key, value)
            return
        raise RawFailure(f'unsupported assignment target {target!r}')

    def operation(self, line):
        # Raw function calls, including multi-return temporaries.
        m = re.fullmatch(r'(T[A-Za-z0-9_]+)\s*=\s*(r\d+|up\d+)\((.*)\)', line)
        if m:
            name, fn, args = m.groups()
            fnval = self.R[int(fn[1:])] if fn.startswith('r') else self.U[int(fn[2:])]
            argv = [self.expr(x) for x in split_args(args)]
            self.calls.append((self.mode, self.pc, fn, fnval, argv))
            if callable(fnval):
                try:
                    result = fnval(*argv)
                except Exception as e:
                    raise RawFailure(f'call {fn} failed: {e}')
            else:
                result = None
            if not isinstance(result, (list, tuple)):
                result = [] if result is None else [result]
            self.T[name] = list(result)
            return
        m = re.fullmatch(r'(r\d+|up\d+)\s*=\s*(r\d+|up\d+)\((.*)\)', line)
        if m:
            target, fn, args = m.groups()
            fnval = self.R[int(fn[1:])] if fn.startswith('r') else self.U[int(fn[2:])]
            argv = [self.expr(x) for x in split_args(args)]
            self.calls.append((self.mode, self.pc, fn, fnval, argv))
            if not callable(fnval):
                value = None
            else:
                try:
                    value = fnval(*argv)
                except Exception as e:
                    raise RawFailure(f'call {fn} failed: {e}')
            self.assign(target, value)
            return
        m = re.fullmatch(r'(.+?)\s*=\s*(.+)', line)
        if not m:
            raise RawFailure(f'unsupported operation {line!r}')
        target, expression = m.groups()
        if re.fullmatch(r'T[A-Za-z0-9_]+', target):
            value = self.expr(expression)
            self.T[target] = value if isinstance(value, list) else [value]
            return
        self.assign(target, self.expr(expression))

    def choose(self, key):
        blocks = self.blocks[key]
        if len(blocks) == 1 and blocks[0]['branch'] is not None:
            block = blocks[0]
            if len(block['edges']) != 2:
                raise RawFailure(f'bad branch edges at {key}')
            return block['edges'][0 if truth(self.expr(block['branch'])) else 1]
        if len(blocks) == 1 and len(blocks[0]['edges']) == 1:
            return blocks[0]['edges'][0]
        # Computed dispatch: the raw jump register holds target-1.
        value = self.R.get(self.jump_reg)
        candidates = []
        for block in blocks:
            for edge in block['edges']:
                if isinstance(value, (int, float)) and edge[1] == int(value) + 1:
                    candidates.append(edge)
        if len(set(candidates)) == 1:
            return candidates[0]
        raise RawFailure(f'unresolved dispatch at {key}, jump r{self.jump_reg}={value!r}, candidates={candidates!r}')

    def run(self, mode, pc, limit=10000):
        self.mode, self.pc = mode, pc
        for _ in range(limit):
            key = (self.mode, self.pc)
            if key not in self.blocks:
                raise RawFailure(f'missing raw node {key}')
            self.path.append(key)
            # Execute all operations from the selected block. For duplicate
            # dispatch blocks there are no operations in the preserved files.
            block = self.blocks[key][0]
            for op in block['ops']:
                self.operation(op)
            if block['return']:
                return {'return': block.get('return_text', 'return'), 'path': self.path, 'R': self.R, 'U': self.U, 'T': self.T}
            next_key = self.choose(key)
            self.mode, self.pc = next_key
        raise RawFailure('limit')

def split_args(text):
    if not text.strip():
        return []
    out, start, depth = [], 0, 0
    for i, c in enumerate(text):
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
        elif c == ',' and depth == 0:
            out.append(text[start:i])
            start = i + 1
    out.append(text[start:])
    return out

if __name__ == '__main__':
    import sys
    value = sys.argv[1] if len(sys.argv) > 1 else 'abc'
    if value.isdigit():
        value = int(value)
    try:
        r = RawCFG(18, 11, vararg=value)
        result = r.run(114, 12)
        print('return', result['return'], 'r20', r.R[20], 'steps', len(r.path))
        print('path', r.path)
        print('calls', r.calls)
    except Exception as e:
        print(type(e).__name__, e)
        print('at', r.mode, r.pc, 'steps', len(r.path))
        print('path', r.path)
        print('R', {k:v for k,v in r.R.items() if v is not None})
        print('calls', r.calls)

import re
import sys
from pathlib import Path

WORD = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
NUMBER = re.compile(r'(?:0[xX][0-9A-Fa-f]+(?:\.[0-9A-Fa-f]*)?(?:[pP][+-]?\d+)?|(?:\d+(?:\.(?!\.)\d*)?|\.\d+)(?:[eE][+-]?\d+)?)')
OPERATORS = ['...', '//=', '..=', '==', '~=', '<=', '>=', '+=', '-=', '*=', '/=', '%=', '^=', '..', '//', '<<', '>>', '::', '->']

def long_delimiter(text, opener):
    equals = 0
    while True:
        close = ']' + '=' * equals + ']'
        if close not in text:
            return '=' * equals, close
        equals += 1

def long_comment(text):
    equals, close = long_delimiter(text, '--')
    return '--[' + equals + '[' + text + ' ' + close

def tokens(source):
    result = []
    i = 0
    n = len(source)
    while i < n:
        if source[i].isspace():
            i += 1
            continue
        if source.startswith('--', i):
            match = re.match(r'--(\[*=\[)', source[i:])
            if match:
                opener = match.group(1)
                equals = opener.count('=')
                close = ']' + '=' * equals + ']'
                end = source.find(close, i + len(opener) + 2)
                end = n if end < 0 else end + len(close)
                result.append(('comment', source[i:end]))
                i = end
            else:
                end = source.find('\n', i)
                end = n if end < 0 else end
                result.append(('comment', long_comment(source[i + 2:end])))
                i = end
            continue
        char = source[i]
        if char in ('\"', "'"):
            quote = char
            start = i
            i += 1
            while i < n:
                if source[i] == '\\':
                    i += 2
                    continue
                if source[i] == quote:
                    i += 1
                    break
                i += 1
            result.append(('string', source[start:i]))
            continue
        match = re.match(r'\[(=*)\[', source[i:])
        if match:
            equals = match.group(1)
            close = ']' + equals + ']'
            start = i
            end = source.find(close, i + len(match.group(0)))
            end = n if end < 0 else end + len(close)
            result.append(('string', source[start:end]))
            i = end
            continue
        match = WORD.match(source, i)
        if match:
            result.append(('word', match.group(0)))
            i = match.end()
            continue
        match = NUMBER.match(source, i)
        if match:
            result.append(('number', match.group(0)))
            i = match.end()
            continue
        for operator in OPERATORS:
            if source.startswith(operator, i):
                result.append(('op', operator))
                i += len(operator)
                break
        else:
            result.append(('op', char))
            i += 1
    return result

def needs_space(previous, current):
    pkind, ptext = previous
    ckind, ctext = current
    if pkind == 'comment' or ckind == 'comment':
        return True
    if pkind in ('word', 'number') and ckind in ('word', 'number'):
        return True
    if pkind == 'number' and ckind == 'op' and ctext.startswith('.'):
        return True
    if ckind == 'number' and pkind == 'op' and ptext.endswith('.'):
        return True
    if pkind == 'string' and ckind in ('word', 'number'):
        return True
    if ckind == 'string' and pkind in ('word', 'number'):
        return True
    if pkind == 'op' and ckind == 'op':
        pair = ptext[-1] + ctext[0]
        if pair in {'--', '[[', ']]', '..', '==', '~=', '<=', '>=', '+=', '-=', '*=', '/=', '%=', '^=', '//', '<<', '>>', '::'}:
            return True
    return False

def minify(source):
    parts = []
    previous = None
    for token in tokens(source):
        if previous is not None and needs_space(previous, token):
            parts.append(' ')
        parts.append(token[1])
        previous = token
    return ''.join(parts)

if __name__ == '__main__':
    source = Path(sys.argv[1]).read_text()
    output = minify(source)
    Path(sys.argv[2]).write_text(output)
    print('bytes', len(output.encode()), 'lines', output.count('\n') + 1)

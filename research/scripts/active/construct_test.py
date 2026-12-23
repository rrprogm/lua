import sys, subprocess
sys.path.insert(0, '/workspace/github__rrprogm__lua')
from obfuscator.compiler import compile_ast
from obfuscator.emitter_v2 import emit_program
from obfuscator.frontend import parse_text

AST = '/tmp/luraph-work/luau-src/build/luau-ast'
LUAU = '/tmp/luraph-work/luau-src/build/luau'

CASES = {
'decrypt_loop': '''local data="abcdef"
local plain={}
local state=1
for i=3,#data do
state=(state*257+101)%65536
plain[i-2]=string.char((string.byte(data,i)-(state%256))%256)
end
print(#plain,plain[1])''',
'varint_break': '''local text="abc"
local pos=1
local v,f
v=0
f=1
while true do
local b=string.byte(text,pos)
pos+=1
v+=(b%128)*f
if b<128 then
break
end
f*=128
end
print(v,pos)''',
'generic_next': '''local lazy={[1]="a",[2]="b"}
for k in next,lazy do
print(k)
end''',
'shaped_dynamic': '''local code={1,2}
local params=3
local t={[1]=2,[2]=code,[3]=params}
print(t[1],t[2][1],t[3])''',
'numeric_for_concat': '''local data="abcdef"
local plain={}
for i=3,#data do
plain[i-2]=string.char(string.byte(data,i))
end
local text=table.concat(plain)
print(text)''',
'while_in_for': '''local data="abcdef"
local plain={}
for i=3,#data do
local v=0
while true do
v+=i
if v>10 then
break
end
end
plain[i-2]=v
end
print(#plain,plain[1],plain[2],plain[3],plain[4])''',
}

for name, source in CASES.items():
    plain = subprocess.run([LUAU, '/dev/stdin'], input=source, capture_output=True, text=True, errors='replace')
    try:
        program = compile_ast(parse_text(source, AST))
        src = emit_program(program, randomize=False, self_modifying=False, anti_tamper=False, lazy_strings=False)
    except Exception as e:
        print(name, 'COMPILE-ERROR', e)
        continue
    path = '/tmp/luraph-work/bisect_%s.lua' % name
    open(path, 'w').write(src)
    obf = subprocess.run([LUAU, path], capture_output=True, text=True, errors='replace')
    ok = plain.returncode == obf.returncode and plain.stdout == obf.stdout
    print(name, 'PASS' if ok else 'FAIL')
    if not ok:
        print('  plain', plain.returncode, repr(plain.stdout), plain.stderr[-200:])
        print('  obf  ', obf.returncode, repr(obf.stdout), obf.stderr[-300:])

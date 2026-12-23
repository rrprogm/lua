import sys, subprocess, tempfile, os
sys.path.insert(0, '/workspace/github__rrprogm__lua')
from obfuscator.compiler import compile_ast
from obfuscator.emitter_v2 import emit_program
from obfuscator.frontend import parse_text

AST = '/tmp/luraph-work/luau-src/build/luau-ast'
LUAU = '/tmp/luraph-work/luau-src/build/luau'

CASES = {
'repeated_local': '''local t={}
for i=1,2 do
local x=i
t[i]=x
end
local y=1
do
local y=2
t[3]=y
end
print(t[1],t[2],t[3],y)''',
'branch_locals': '''local tag=5
local t={}
if tag==0 then
local length=1
t[1]=length
elseif tag==5 then
local length=2
local raw={}
t[2]=length
else
local length=3
local raw={}
t[3]=length
end
print(t[1],t[2],t[3])''',
'nested_index_assign': '''local constants={[0]={}}
local lazy={[1]="a"}
for k in next,lazy do
constants[0][k]=k
end
print(constants[0][1])''',
'nested_maker_call': '''local K={[1502]={[9]=function(K,P,U) return function() return 42 end end}}
local x=K[1502][9](K,K[1502],{})
print(x())''',
'metatable_shape': '''local constants={}
local lazy_fn=function() return 1 end
setmetatable(constants,{__index=lazy_fn})
print(constants.foo)==nil''',
'checksum_block': '''local K={Checksum=5}
local s="abc"
if K.Checksum then
local hash=5381
for i=1,#s do
hash=(hash*33+string.byte(s,i))%2147483647
end
if hash~=K.Checksum then
error("LPH_CRASH")
end
end
print(hash)''',
'nil_assign': '''local constants={}
local i=1
constants[i]=nil
constants[i]=true
constants[i]=false
print(constants[i])''',
}

for name, source in CASES.items():
    with tempfile.NamedTemporaryFile('w', suffix='.lua', delete=False) as f:
        f.write(source)
        plain_path = f.name
    plain = subprocess.run([LUAU, plain_path], capture_output=True, text=True, errors='replace')
    os.unlink(plain_path)
    try:
        program = compile_ast(parse_text(source, AST))
        src = emit_program(program, randomize=False, self_modifying=False, anti_tamper=False, lazy_strings=False)
    except Exception as e:
        print(name, 'COMPILE-ERROR', e)
        continue
    path = '/tmp/luraph-work/bisect2_%s.lua' % name
    open(path, 'w').write(src)
    obf = subprocess.run([LUAU, path], capture_output=True, text=True, errors='replace')
    ok = plain.returncode == obf.returncode and plain.stdout == obf.stdout
    print(name, 'PASS' if ok else 'FAIL')
    if not ok:
        print('  plain', plain.returncode, repr(plain.stdout), plain.stderr[-200:])
        print('  obf  ', obf.returncode, repr(obf.stdout), obf.stderr[-300:])

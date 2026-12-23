"""Self-hosted runtime support compiled into loader VM prototypes.

The outer and payload decoders, integrity verifier, trap and lazy-string
decoder are written as Luau source and compiled with the same frontend as user
programs. Their instructions are emitted as plain proto data and executed by
the loader VM, so the plaintext output no longer contains the stream cipher,
checksum, payload parser or lazy decoder as readable Lua functions.
"""

from . import ir
from . import outer as outer_codec
from . import vm
from .frontend import parse_text
from .compiler import compile_ast

BOOTSTRAP_KEY = 1500
ROOT_LOADER_KEY = 1501
LAZY_KEY = 1502
OUTER_KEY = 1503
SHAPE_BASE = 6000

_VARINT = """v=0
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
"""

_BOOTSTRAP = """function(K,s)
if K.Checksum then
local hash=5381
for i=1,#s do
hash=(hash*33+string.byte(s,i))%2147483647
end
if hash~=K.Checksum then
error("LPH_CRASH")
end
end
local data=string.sub(s,5)
local state=string.byte(data,1)*256+string.byte(data,2)
local plain={}
for i=3,#data do
state=(state*257+101)%65536
plain[i-2]=string.char((string.byte(data,i)-(state%256))%256)
end
local text=table.concat(plain)
local pos=1
local v,f
""" + _VARINT + """local count=v
local result={}
for p=1,count do
local code={}
local numeric_mode,numeric_entry,numeric_L,numeric_K,numeric_o
""" + _VARINT + """local n=v
if n==2147483647 then
""" + _VARINT + """numeric_mode=v
""" + _VARINT + """numeric_entry=v
""" + _VARINT + """local array_count=v
numeric_L={}
numeric_K={}
numeric_o={}
for i=1,array_count do
""" + _VARINT + """numeric_L[i]=v
end
for i=1,array_count do
""" + _VARINT + """numeric_K[i]=v
end
for i=1,array_count do
""" + _VARINT + """code[i]=v
end
for i=1,array_count do
""" + _VARINT + """numeric_o[i]=v
end
else
for i=1,n do
""" + _VARINT + """code[i]=v
end
end
local constants={}
local lazy={}
local nonces={}
""" + _VARINT + """local cn=v
for i=1,cn do
local tag=string.byte(text,pos)
pos+=1
if tag==0 then
constants[i]=nil
elseif tag==3 then
constants[i]=true
elseif tag==4 then
constants[i]=false
elseif tag==5 then
local seed=string.byte(text,pos)
pos+=1
""" + _VARINT + """local length=v
local raw={}
for j=1,length do
raw[j]=string.char(string.byte(text,pos))
pos+=1
end
lazy[i]=table.concat(raw)
nonces[i]=seed
else
""" + _VARINT + """local length=v
local raw={}
for j=1,length do
raw[j]=string.char(string.byte(text,pos))
pos+=1
end
local value=table.concat(raw)
if tag==1 then
constants[i]=tonumber(value)
else
constants[i]=value
end
end
end
if next(lazy)~=nil then
constants[-1]=lazy
constants[-2]=nonces
constants[0]={}
for k in next,lazy do
constants[0][k]=k
end
local lazy_fn=K[1502][9](K,K[1502],{})
setmetatable(constants,{__index=lazy_fn})
end
""" + _VARINT + """local params=v
local vararg=string.byte(text,pos)
pos+=1
""" + _VARINT + """local depth=v
""" + _VARINT + """local reg_count=v
local proto={[1]=2,[2]=code,[3]=constants,[4]=params,[5]=vararg,[6]=depth,[7]=reg_count}
if numeric_mode then
proto[10]=numeric_L
proto[11]=numeric_K
proto[13]=numeric_o
proto[14]=numeric_mode
proto[15]=numeric_entry
end
result[p]=proto
end
return result
end"""

_LAZY = """function(t,k)
local encrypted=t[-1]
local raw=encrypted and encrypted[k]
if raw==nil then
return nil
end
local state=t[-2][k]
local out={}
for i=1,#raw do
state=(state*257+101)%65536
out[i]=string.char((string.byte(raw,i)-(state%256))%256)
end
local value=table.concat(out)
rawset(t,k,value)
encrypted[k]=nil
return value
end"""


def compile_runtime(luau_ast, include_outer=False, outer_subtract=outer_codec.DEFAULT_SUBTRACT, outer_digit_order=outer_codec.DEFAULT_DIGIT_ORDER, outer_with_substitutions=False):
    functions = [_BOOTSTRAP, _LAZY]
    if include_outer:
        functions.append(outer_codec.decoder_function(outer_subtract, outer_digit_order, with_substitutions=outer_with_substitutions))
    source = "return " + ",".join(functions)
    program = compile_ast(parse_text(source, luau_ast))
    expected = 4 if include_outer else 3
    if len(program.protos) != expected:
        raise ValueError("unexpected runtime proto count %d" % len(program.protos))
    bootstrap, lazy = program.protos[1], program.protos[2]
    protos = [bootstrap, lazy]
    if include_outer:
        protos.append(program.protos[3])
    for proto in protos:
        for ins in proto.instructions:
            if ins.op in (vm.RETURNMIXED, vm.RETURNCALL, vm.CLOSURE, vm.CLOSUREX, vm.GETUP, vm.SETUP):
                raise ValueError("runtime proto uses unsupported opcode %d" % ins.op)
    if include_outer:
        return program, bootstrap, lazy, program.protos[3]
    return program, bootstrap, lazy


def root_loader_proto():
    return ir.Proto(
        instructions=[ir.Instruction(vm.CALLROOT), ir.Instruction(vm.RETURN, 1, 0)],
        reg_count=32,
    )


def combined_proto(protos):
    return ir.Proto(instructions=[ins for proto in protos for ins in proto.instructions])

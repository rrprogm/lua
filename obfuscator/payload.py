"""Luau-side decoders for serialized LPH payloads and lazy strings."""


def lazy_index_function():
    return r'''function(t,k)
local encrypted=t[-1]
local raw=encrypted and encrypted[k]
if raw==nil then return nil end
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
end'''


def decoder_function():
    return r'''function(K,s)
local data=string.sub(s,5)
local state=string.byte(data,1)*256+string.byte(data,2)
local plain={}
for i=3,#data do
state=(state*257+101)%65536
plain[i-2]=string.char((string.byte(data,i)-(state%256))%256)
end
local text=table.concat(plain)
local pos=1
local function varint()
local value=0
local factor=1
while true do
local b=string.byte(text,pos)
pos+=1
value+=(b%128)*factor
if b<128 then return value end
factor*=128
end
end
local function read_bytes(n)
local out={}
for i=1,n do
out[i]=string.char(string.byte(text,pos))
pos+=1
end
return table.concat(out)
end
local count=varint()
local result={}
for p=1,count do
local code={}
local numeric_mode,numeric_entry,numeric_L,numeric_K,numeric_o
local n=varint()
if n==2147483647 then
numeric_mode=varint()
numeric_entry=varint()
local array_count=varint()
numeric_L={}
numeric_K={}
numeric_o={}
for i=1,array_count do numeric_L[i]=varint() end
for i=1,array_count do numeric_K[i]=varint() end
for i=1,array_count do code[i]=varint() end
for i=1,array_count do numeric_o[i]=varint() end
else
for i=1,n do code[i]=varint() end
end
local constants={}
local lazy={}
local nonces={}
local cn=varint()
for i=1,cn do
local tag=string.byte(text,pos)
pos+=1
if tag==0 then constants[i]=nil
elseif tag==3 then constants[i]=true
elseif tag==4 then constants[i]=false
elseif tag==5 then
local seed=string.byte(text,pos)
pos+=1
local length=varint()
lazy[i]=read_bytes(length)
nonces[i]=seed
else
local length=varint()
local raw=read_bytes(length)
if tag==1 then constants[i]=tonumber(raw) else constants[i]=raw end
end
end
if next(lazy)~=nil then
constants[-1]=lazy
constants[-2]=nonces
constants[0]={}
for k in next,lazy do constants[0][k]=k end
setmetatable(constants,{__index=K[3001]})
end
local params=varint()
local vararg=string.byte(text,pos)
pos+=1
local depth=varint()
local reg_count=varint()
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
end'''


def verifier_function():
    return r'''function(K,s)
local hash=5381
for i=1,#s do hash=(hash*33+string.byte(s,i))%2147483647 end
return hash==K.Checksum
end'''


def trap_factory():
    return r'''function(K)
local state=12345
local function next_state()
state=(state*257+101)%65536
return state
end
return function()
if next_state()~=0 then error("LPH_CRASH") end
end
end'''


def decoder_entry(anti_tamper=True, outer=False):
    if outer:
        payload = "local payload=K[3004](K,K.Payload)\n"
    else:
        payload = "local payload=K.Payload\n"
    check = "if not K[3003](K,payload) then K[3002](K)() end\n" if anti_tamper else ""
    return payload + check + """local decoded=K[3000](K,payload)
for i=1,#decoded do
local proto=decoded[i]
if proto[14]==0 then proto[9]=K[2003] elseif proto[14] then proto[9]=K[2002] elseif K.__MK0 then proto[9]=K.__MK0 else proto[9]=K[2002] end
K[999+i]=proto
end"""

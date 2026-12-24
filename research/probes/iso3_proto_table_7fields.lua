-- This file was protected using Luraph Obfuscator v15.2 [https://lura.ph/]

return setmetatable({
[1]=bit32.bxor,
[2]=buffer.readu8,
[3]=buffer.writeu8,
[4]=string.char,
[5]=table.insert,
[6]=math.floor,
[7]=type,
[8]=pcall,
[9]=setmetatable,
[10]=unpack,
[11]=table.create,
[12]=table.pack,
[13]=table.unpack,
[14]=select,
[15]=string.byte,
[16]=string.sub,
[17]=table.concat,
[18]=tonumber,
[19]=error,
[20]=next,
[5000]=function()local t={} return t end,
[5001]=function()local t={false,false}t[1]=nil;t[2]=nil; return t end,
[5002]=function()local t={false}t[1]=nil; return t end,
[5003]=function()local t={[1]=false,[2]=false,[3]=false,[4]=false,[5]=false,[6]=false,[7]=false}t[1]=nil;t[2]=nil;t[3]=nil;t[4]=nil;t[5]=nil;t[6]=nil;t[7]=nil; return t end,
Payload="LPH:\076\080\182\198\131\020\075\174\019\122\222\068\167\013\118\215\059\162\008\111\207\053\159\255\099\201\052\147\247\093\201\040\139\011\094\194\038\158\242\127\179\051\134\232\074\197\026\047\222\064\189\075\111\212\084\167\010\112\231\059\080\255\097\225\052\147\251\115\200\221\140\238\098\194\029\130\246\080\177\022\124\235\072\170\029\126\221\073\164\020\110\210\056\169\005\102\217\060\153\007\109\199\051\154\035\103\190\034\136\252\082\182\028\145\230\074\189\036\136\239\068\186\018\114\216\079\166\006\121\226\068\173\014\120\201\046\162\006\093\194\053\160\255\097\201\044\147\247\093\195\045\138\019\094\175\018\120\243\071\166\012\136\214\058\173\027\127\230\066\177\253\098\214\065\145\246\105\217\058\149\253\096\206\043\145\254\102\190\024\151\227\070\186\044\117\218\078\190\009\110\225\084\183\013\117\216\075\163\009\123\225\054\144\018\091\190\050\167\237\082\198\057\129\230\089\207\050\133\237\080\198\027\129\246\092\174\008\141\211\054\170\034\101\202\062\180\249\094\209\074\173\253\101\200\065\147\249\113\215\038\128\008\080\174\034\157\221\066\182\047\113\214\073\197\040\117\221\064\188\011\113\236\082\158\039\130\196\038\140\023\086\186\032\172\238\078\193\064\163\009\072\213\022\118\232\107\179\021\124\000\071\171\016\146\248\094\165\038\135\239\044\189\251\090\204\083\158\249\096\232\050\143\244\122\224\070\137\014\107\215\016\165\225\062\176\059\135\221\068\208\027\115\216\098\200\046\109\246\079\191\244\141\198\034\148\035\110\193\040\184\002\087\188\074\176\022\081\222\051\167\216\117\165\006\120\011\085\165\012\160\233\059\160\050\152\254\053\198\023\143\188\093\136\234\092\243\060\137\240\136\208\031\132\026\128\230\025\174\251\119\161\069\106\206\064\219\001\109\212\112\149\003\104\002\104\206\253\122\250\096\134\235\080\185\047\153\225\070\015\091\117\218\065\234\084\110\213\133\158\002\104\026\050\150\008\172\018\120\144\067\090\190\048\207\057\161\185\110\130\230\076\003\022\122\236\149\251\097\116\044\066\162\020\188\034\138\156\085\102\202\060\220\073\179\197\128\142\242\088\021\034\134\248\167\013\115\128\062\079\174\032\206\052\156\168\103\114\214\072\233\091\197\209\145\154\254\100\038\046\146\004\184\030\132\140\079\088\186\044\206\069\173\199\094\195\230\073\241\087\118\242\065\165\010\120\213\058\207\004\105\253\051\152\051\098\199\097\145\246\140\192\037\188\239\085\233\083\131\232\128\178\023\176\224\069\170\119",
[3000]=function(K,s)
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
local n=varint()
for i=1,n do code[i]=varint() end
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
result[p]={[1]=2,[2]=code,[3]=constants,[4]=params,[5]=vararg,[6]=depth,[7]=reg_count}
end
return result
end,
[1500]={[1]=2,[2]={39,0,0,0,23,1,0,0},[3]={}},
[2001]=function(K,P,U)
local code=P[P[1]]
local const=P[3]
local original_tostring=tostring
local call_results={}
local S,h
S,h=1,function(...)
local regs=table.create(32)
local pc=1
while true do local op=code[pc] if op==23 then do return unpack(regs,code[pc+1],code[pc+1]+code[pc+2]-1) end elseif op==39 then do local f=K[1000][9](K,K[1000],{});local r=table.pack(f(...));return unpack(r,1,r.n) end end end
end
return h
end,
[2000]=function(K,A,B,C,D,E,F,G)
local P={A,B,C,D,E,F,G}
local code=P[P[1]]
local const=P[3]
local original_tostring=tostring
return function(U)
local call_results={}
return function(...)
local regs=table.create(104)
local pc=1
while true do local op=code[pc] if op<=20 then if op<=3 then if op<=1 then if op==1 then regs[code[pc+1]]=const[code[pc+2]];pc+=4 end else if op<=2 then if op==2 then regs[code[pc+1]]=regs[code[pc+2]];pc+=4 end else if op==3 then regs[code[pc+1]]=regs[code[pc+2]]+regs[code[pc+3]];pc+=4 end end end else if op<=14 then if op<=13 then if op==13 then regs[code[pc+1]]=regs[code[pc+2]][regs[code[pc+3]]];pc+=4 end else if op==14 then regs[code[pc+2]][regs[code[pc+3]]]=regs[code[pc+1]];pc+=4 end end else if op<=15 then if op==15 then regs[code[pc+1]]={};pc+=4 end else if op==20 then local r=table.pack(regs[code[pc+2]](unpack(regs,code[pc+2]+1,code[pc+2]+code[pc+3])));call_results=r;regs[code[pc+1]]=r[1];pc+=4 end end end end else if op<=25 then if op<=23 then if op==23 then return unpack(regs,code[pc+1],code[pc+1]+code[pc+2]-1) end else if op<=24 then if op==24 then pc=code[pc+1] end else if op==25 then if regs[code[pc+1]] then pc=code[pc+2] else pc+=4 end end end end else if op<=27 then if op<=26 then if op==26 then if not regs[code[pc+1]] then pc=code[pc+2] else pc+=4 end end else if op==27 then regs[code[pc+1]]=regs[code[pc+2]]<regs[code[pc+3]];pc+=4 end end else if op<=48 then if op==48 then regs[code[pc+1]]=K[5000+code[pc+2]]();pc+=4 end else if op==100 then regs[code[pc+1]]=getfenv()["print"];pc+=4 end end end end end if op==998 and (1+1==3) then error("junk") end end
end
end
end,
[2002]=function(K,P,U)
local code=P[P[1]]
local const=P[3]
local original_tostring=tostring
local call_results={}
local S,h
S,h=1,function(...)
local regs=table.create(104)
local pc=1
while true do local op=code[pc] if op<=20 then if op<=3 then if op<=1 then if op==1 then regs[code[pc+1]]=const[code[pc+2]];pc+=4 end else if op<=2 then if op==2 then regs[code[pc+1]]=regs[code[pc+2]];pc+=4 end else if op==3 then regs[code[pc+1]]=regs[code[pc+2]]+regs[code[pc+3]];pc+=4 end end end else if op<=14 then if op<=13 then if op==13 then regs[code[pc+1]]=regs[code[pc+2]][regs[code[pc+3]]];pc+=4 end else if op==14 then regs[code[pc+2]][regs[code[pc+3]]]=regs[code[pc+1]];pc+=4 end end else if op<=15 then if op==15 then regs[code[pc+1]]={};pc+=4 end else if op==20 then local r=table.pack(regs[code[pc+2]](unpack(regs,code[pc+2]+1,code[pc+2]+code[pc+3])));call_results=r;regs[code[pc+1]]=r[1];pc+=4 end end end end else if op<=25 then if op<=23 then if op==23 then return unpack(regs,code[pc+1],code[pc+1]+code[pc+2]-1) end else if op<=24 then if op==24 then pc=code[pc+1] end else if op==25 then if regs[code[pc+1]] then pc=code[pc+2] else pc+=4 end end end end else if op<=27 then if op<=26 then if op==26 then if not regs[code[pc+1]] then pc=code[pc+2] else pc+=4 end end else if op==27 then regs[code[pc+1]]=regs[code[pc+2]]<regs[code[pc+3]];pc+=4 end end else if op<=48 then if op==48 then regs[code[pc+1]]=K[5000+code[pc+2]]();pc+=4 end else if op==100 then regs[code[pc+1]]=getfenv()["print"];pc+=4 end end end end end if op==998 and (1+1==3) then error("junk") end end
end
return h
end,
Oo=function(K)
local decoded=K[3000](K,K.Payload)
for i=1,#decoded do
local proto=decoded[i]
if K.__MK0 then proto[9]=K.__MK0 else proto[9]=K[2002] end
K[999+i]=proto
end
local loader=K[2001](K,K[1500],nil)
return loader
end
},{ }):Oo()(...)

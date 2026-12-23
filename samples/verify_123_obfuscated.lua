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
Payload="LPH:\076\080\182\166\128\229\075\111\151\181\221\068\168\014\113\215\064\098\137\167\207\054\156\003\099\201\051\085\123\153\193\039\146\178\217\247\031\133\241\018\055\085\125\253\080\180\024\144\228\113\165\037\120\218\060\183\012\241\206\050\175\061\097\198\070\153\252\098\217\045\018\239\083\211\038\133\237\101\186\159\124\224\084\180\015\116\232\066\163\008\110\221\252\032\062\102\217\058\153\005\096\208\235\018\048\088\190\047\077\112\142\182\041\140\233\087\189\023\131\234\167\186\013\114\217\075\179\006\109\224\054\154\012\119\205\057\160\012\097\207\052\157\004\106\205\047\133\234\081\194\040\126\230\075\176\025\143\249\065\166\034\113\213\058\165\009\143\216\052\237\196\133\076\041\217\117\064\011\038\139\032\085\186\081\132\233\125\179\024\179\226\071\225\016\117\218\092",
Checksum=715691155,
[3002]=function(v_8ioXBj)
local v_pnZTEC=12345
local function v_PITbzx()
v_pnZTEC=(v_pnZTEC*257+101)%65536
return v_pnZTEC
end
return function()
if v_PITbzx()~=0 then error("LPH_CRASH") end
end
end,
[3003]=function(v_8ioXBj,v_JG98Ty)
local v_M7w8Vt=5381
for v_JFAOGC=1,#v_JG98Ty do v_M7w8Vt=(v_M7w8Vt*33+string.byte(v_JG98Ty,v_JFAOGC))%2147483647 end
return v_M7w8Vt==v_8ioXBj.Checksum
end,
[3000]=function(v_8ioXBj,v_JG98Ty)
local v_lcg5Xq=string.sub(v_JG98Ty,5)
local v_pnZTEC=string.byte(v_lcg5Xq,1)*256+string.byte(v_lcg5Xq,2)
local v_Q6wdFF={}
for v_JFAOGC=3,#v_lcg5Xq do
v_pnZTEC=(v_pnZTEC*257+101)%65536
v_Q6wdFF[v_JFAOGC-2]=string.char((string.byte(v_lcg5Xq,v_JFAOGC)-(v_pnZTEC%256))%256)
end
local v_BegUxn=table.concat(v_Q6wdFF)
local v_kUte5u=1
local function varint()
local v_KyagCo=0
local factor=1
while true do
local v_52pN4q=string.byte(v_BegUxn,v_kUte5u)
v_kUte5u+=1
v_KyagCo+=(v_52pN4q%128)*factor
if v_52pN4q<128 then return v_KyagCo end
factor*=128
end
end
local function read_bytes(v_onUmIS)
local v_BgXO5j={}
for v_JFAOGC=1,v_onUmIS do
v_BgXO5j[v_JFAOGC]=string.char(string.byte(v_BegUxn,v_kUte5u))
v_kUte5u+=1
end
return table.concat(v_BgXO5j)
end
local v_XBoLlW=varint()
local v_Ozro30={}
for v_MVIRjM=1,v_XBoLlW do
local v_cQsDGf={}
local v_onUmIS=varint()
for v_JFAOGC=1,v_onUmIS do v_cQsDGf[v_JFAOGC]=varint() end
local v_9ZfOIn={}
local v_Ajilz7={}
local v_aZrBee={}
local v_rdH9RN=varint()
for v_JFAOGC=1,v_rdH9RN do
local v_4UB9my=string.byte(v_BegUxn,v_kUte5u)
v_kUte5u+=1
if v_4UB9my==0 then v_9ZfOIn[v_JFAOGC]=nil
elseif v_4UB9my==3 then v_9ZfOIn[v_JFAOGC]=true
elseif v_4UB9my==4 then v_9ZfOIn[v_JFAOGC]=false
elseif v_4UB9my==5 then
local v_XC4iMI=string.byte(v_BegUxn,v_kUte5u)
v_kUte5u+=1
local v_h9BDxf=varint()
v_Ajilz7[v_JFAOGC]=read_bytes(v_h9BDxf)
v_aZrBee[v_JFAOGC]=v_XC4iMI
else
local v_h9BDxf=varint()
local v_Y3CGeq=read_bytes(v_h9BDxf)
if v_4UB9my==1 then v_9ZfOIn[v_JFAOGC]=tonumber(v_Y3CGeq) else v_9ZfOIn[v_JFAOGC]=v_Y3CGeq end
end
end
if next(v_Ajilz7)~=nil then
v_9ZfOIn[-1]=v_Ajilz7
v_9ZfOIn[-2]=v_aZrBee
v_9ZfOIn[0]={}
for v_rSyK0v in next,v_Ajilz7 do v_9ZfOIn[0][v_rSyK0v]=v_rSyK0v end
setmetatable(v_9ZfOIn,{__index=v_8ioXBj[3001]})
end
local v_d6hSRx=varint()
local v_0ziafN=string.byte(v_BegUxn,v_kUte5u)
v_kUte5u+=1
local v_YTDCWV=varint()
local v_YDwTTO=varint()
v_Ozro30[v_MVIRjM]={[1]=2,[2]=v_cQsDGf,[3]=v_9ZfOIn,[4]=v_d6hSRx,[5]=v_0ziafN,[6]=v_YTDCWV,[7]=v_YDwTTO}
end
return v_Ozro30
end,
[3001]=function(v_kSqM9k,v_rSyK0v)
local v_PKXbUM=v_kSqM9k[-1]
local v_Y3CGeq=v_PKXbUM and v_PKXbUM[v_rSyK0v]
if v_Y3CGeq==nil then return nil end
local v_pnZTEC=v_kSqM9k[-2][v_rSyK0v]
local v_BgXO5j={}
for v_JFAOGC=1,#v_Y3CGeq do
v_pnZTEC=(v_pnZTEC*257+101)%65536
v_BgXO5j[v_JFAOGC]=string.char((string.byte(v_Y3CGeq,v_JFAOGC)-(v_pnZTEC%256))%256)
end
local v_KyagCo=table.concat(v_BgXO5j)
rawset(v_kSqM9k,v_rSyK0v,v_KyagCo)
v_PKXbUM[v_rSyK0v]=nil
return v_KyagCo
end,
[1500]={[1]=2,[2]={39,0,0,0,23,1,0,0},[3]={}},
[2001]=function(v_8ioXBj,v_ZtEcN9,v_QDoAy4)
local v_cQsDGf=v_ZtEcN9[v_ZtEcN9[1]]
local v_X5Si3F=v_ZtEcN9[3]
local original_tostring=tostring
local v_1FTDCn={}
local v_1wHzfc,v_VtfZii
v_1wHzfc,v_VtfZii=1,function(...)
local v_VPoaAE=table.create(32)
local v_cmQwJD=1
while true do local v_HKtb72=v_cQsDGf[v_cmQwJD] if v_HKtb72==23 then do return unpack(v_VPoaAE,v_cQsDGf[v_cmQwJD+1],v_cQsDGf[v_cmQwJD+1]+v_cQsDGf[v_cmQwJD+2]-1) end elseif v_HKtb72==39 then do local v_HOTdcq=v_8ioXBj[1000][9](v_8ioXBj,v_8ioXBj[1000],{});local v_I5XFE7=table.pack(v_HOTdcq(...));return unpack(v_I5XFE7,1,v_I5XFE7.n) end end end
end
return v_VtfZii
end,
[2000]=function(v_8ioXBj,A,B,C,D,E,F,G)
local v_ZtEcN9={A,B,C,D,E,F,G}
local v_cQsDGf=v_ZtEcN9[v_ZtEcN9[1]]
local v_X5Si3F=v_ZtEcN9[3]
local original_tostring=tostring
return function(v_QDoAy4)
local v_1FTDCn={}
return function(...)
local v_VPoaAE=table.create(32)
local v_cmQwJD=1
while true do local v_HKtb72=v_cQsDGf[v_cmQwJD] if v_HKtb72<=15 then if v_HKtb72<=3 then if v_HKtb72<=1 then if v_HKtb72==1 then local v_3bgDbZ=v_cQsDGf[v_cmQwJD+2] if v_3bgDbZ>=1000000 then v_cQsDGf[v_cmQwJD+2]=v_3bgDbZ-1000000 else v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_X5Si3F[v_cQsDGf[v_cmQwJD+2]];v_cmQwJD+=4 end end else if v_HKtb72<=2 then if v_HKtb72==2 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+2]];v_cmQwJD+=4 end else if v_HKtb72==3 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+2]]+v_VPoaAE[v_cQsDGf[v_cmQwJD+3]];v_cmQwJD+=4 end end end else if v_HKtb72<=13 then if v_HKtb72==13 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+2]][v_VPoaAE[v_cQsDGf[v_cmQwJD+3]]];v_cmQwJD+=4 end else if v_HKtb72<=14 then if v_HKtb72==14 then v_VPoaAE[v_cQsDGf[v_cmQwJD+2]][v_VPoaAE[v_cQsDGf[v_cmQwJD+3]]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+1]];v_cmQwJD+=4 end else if v_HKtb72==15 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]={};v_cmQwJD+=4 end end end end else if v_HKtb72<=24 then if v_HKtb72<=18 then if v_HKtb72==18 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+1]](v_VPoaAE[v_cQsDGf[v_cmQwJD+1]+1],v_VPoaAE[v_cQsDGf[v_cmQwJD+1]+2]);v_cmQwJD+=4 end else if v_HKtb72<=23 then if v_HKtb72==23 then return unpack(v_VPoaAE,v_cQsDGf[v_cmQwJD+1],v_cQsDGf[v_cmQwJD+1]+v_cQsDGf[v_cmQwJD+2]-1) end else if v_HKtb72==24 then v_cmQwJD=v_cQsDGf[v_cmQwJD+1] end end end else if v_HKtb72<=26 then if v_HKtb72<=25 then if v_HKtb72==25 then if v_VPoaAE[v_cQsDGf[v_cmQwJD+1]] then v_cmQwJD=v_cQsDGf[v_cmQwJD+2] else v_cmQwJD+=4 end end else if v_HKtb72==26 then if not v_VPoaAE[v_cQsDGf[v_cmQwJD+1]] then v_cmQwJD=v_cQsDGf[v_cmQwJD+2] else v_cmQwJD+=4 end end end else if v_HKtb72<=27 then if v_HKtb72==27 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+2]]<v_VPoaAE[v_cQsDGf[v_cmQwJD+3]];v_cmQwJD+=4 end else if v_HKtb72==100 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=getfenv()["print"];v_cmQwJD+=4 end end end end end if v_HKtb72==998 and (1+1==3) then error("junk") end end
end
end
end,
[2002]=function(v_8ioXBj,v_ZtEcN9,v_QDoAy4)
local v_cQsDGf=v_ZtEcN9[v_ZtEcN9[1]]
local v_X5Si3F=v_ZtEcN9[3]
local original_tostring=tostring
local v_1FTDCn={}
local v_1wHzfc,v_VtfZii
v_1wHzfc,v_VtfZii=1,function(...)
local v_VPoaAE=table.create(32)
local v_cmQwJD=1
while true do local v_HKtb72=v_cQsDGf[v_cmQwJD] if v_HKtb72<=15 then if v_HKtb72<=3 then if v_HKtb72<=1 then if v_HKtb72==1 then local v_3bgDbZ=v_cQsDGf[v_cmQwJD+2] if v_3bgDbZ>=1000000 then v_cQsDGf[v_cmQwJD+2]=v_3bgDbZ-1000000 else v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_X5Si3F[v_cQsDGf[v_cmQwJD+2]];v_cmQwJD+=4 end end else if v_HKtb72<=2 then if v_HKtb72==2 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+2]];v_cmQwJD+=4 end else if v_HKtb72==3 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+2]]+v_VPoaAE[v_cQsDGf[v_cmQwJD+3]];v_cmQwJD+=4 end end end else if v_HKtb72<=13 then if v_HKtb72==13 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+2]][v_VPoaAE[v_cQsDGf[v_cmQwJD+3]]];v_cmQwJD+=4 end else if v_HKtb72<=14 then if v_HKtb72==14 then v_VPoaAE[v_cQsDGf[v_cmQwJD+2]][v_VPoaAE[v_cQsDGf[v_cmQwJD+3]]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+1]];v_cmQwJD+=4 end else if v_HKtb72==15 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]={};v_cmQwJD+=4 end end end end else if v_HKtb72<=24 then if v_HKtb72<=18 then if v_HKtb72==18 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+1]](v_VPoaAE[v_cQsDGf[v_cmQwJD+1]+1],v_VPoaAE[v_cQsDGf[v_cmQwJD+1]+2]);v_cmQwJD+=4 end else if v_HKtb72<=23 then if v_HKtb72==23 then return unpack(v_VPoaAE,v_cQsDGf[v_cmQwJD+1],v_cQsDGf[v_cmQwJD+1]+v_cQsDGf[v_cmQwJD+2]-1) end else if v_HKtb72==24 then v_cmQwJD=v_cQsDGf[v_cmQwJD+1] end end end else if v_HKtb72<=26 then if v_HKtb72<=25 then if v_HKtb72==25 then if v_VPoaAE[v_cQsDGf[v_cmQwJD+1]] then v_cmQwJD=v_cQsDGf[v_cmQwJD+2] else v_cmQwJD+=4 end end else if v_HKtb72==26 then if not v_VPoaAE[v_cQsDGf[v_cmQwJD+1]] then v_cmQwJD=v_cQsDGf[v_cmQwJD+2] else v_cmQwJD+=4 end end end else if v_HKtb72<=27 then if v_HKtb72==27 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=v_VPoaAE[v_cQsDGf[v_cmQwJD+2]]<v_VPoaAE[v_cQsDGf[v_cmQwJD+3]];v_cmQwJD+=4 end else if v_HKtb72==100 then v_VPoaAE[v_cQsDGf[v_cmQwJD+1]]=getfenv()["print"];v_cmQwJD+=4 end end end end end if v_HKtb72==998 and (1+1==3) then error("junk") end end
end
return v_VtfZii
end,
v_0aOeht=function(v_8ioXBj)
if not v_8ioXBj[3003](v_8ioXBj,v_8ioXBj.Payload) then v_8ioXBj[3002](v_8ioXBj)() end
local v_cz7uQd=v_8ioXBj[3000](v_8ioXBj,v_8ioXBj.Payload)
for v_JFAOGC=1,#v_cz7uQd do
local proto=v_cz7uQd[v_JFAOGC]
if v_8ioXBj.__MK0 then proto[9]=v_8ioXBj.__MK0 else proto[9]=v_8ioXBj[2002] end
v_8ioXBj[999+v_JFAOGC]=proto
end
local loader=v_8ioXBj[2001](v_8ioXBj,v_8ioXBj[1500],nil)
return loader
end
},{ }):v_0aOeht()(...)

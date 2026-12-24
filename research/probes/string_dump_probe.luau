for k,v in pairs(string) do print(k,type(v)) end
local f=function(a,b)return a+b end
if string.dump then local d=string.dump(f);print('dump',type(d),#d) end

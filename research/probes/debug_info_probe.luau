print('debug table')
for k,v in pairs(debug) do print(k,type(v)) end
local function f()
	for level=1,5 do
		print('level',level,'s',debug.info(level,'s'),'l',debug.info(level,'l'),'n',debug.info(level,'n'),'a',debug.info(level,'a'))
	end
end
local function g() f() end
g()

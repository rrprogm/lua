local function show(tag)
	for level=1,4 do
		local src,line,name,fn,np,var=debug.info(level,'slnfa')
		print(tag,level,src,line,name,fn,np,var)
		if fn then print('  func info',debug.info(fn,'s'),debug.info(fn,'l'),debug.info(fn,'n'),debug.info(fn,'a')) end
	end
end
local t={}
t.Hj=function() show('Hj') end
t.Hj()

local t = setmetatable({}, {__tostring = function() return "TABLE" end})
local x = 2
print(`x={x} nil={nil} bool={true} table={t}`)
tostring = function() return "CHANGED" end
print(`after={1}`)

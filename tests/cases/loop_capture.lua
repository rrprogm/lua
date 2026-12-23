local fs = {}
for i = 1, 3 do
  local y = i * 2
  fs[i] = function() return y end
end
print(fs[1](), fs[2](), fs[3]())
local gs = {}
for k, v in ipairs({4, 5, 6}) do
  gs[k] = function() return v end
end
print(gs[1](), gs[2](), gs[3]())

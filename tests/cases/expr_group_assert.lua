local function pair()
  return 2, 3
end
local a, b = (pair())
local c, d = pair()
print(a, b, c, d)
print((pair()) :: number)

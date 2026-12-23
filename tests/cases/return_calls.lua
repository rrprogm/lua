local function pair()
  return 2, 3
end
local function trailingCall()
  return 1, pair()
end
local a, b, c = trailingCall()
print(a, b, c)

local function mixed(...)
  return 0, pair(), ...
end
local d, e, f, g, h = mixed(7, 8)
print(d, e, f, g, h)

local function nilPair()
  return nil, 2
end
local function nilCall()
  return 1, nilPair()
end
local i, j, k = nilCall()
print(i, j, k)

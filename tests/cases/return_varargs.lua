local function middle(...)
  return 1, ..., 3
end
local a, b, c, d = middle(2, 4)
print(a, b, c, d)

local function last(...)
  return 1, 2, ...
end
local e, f, g, h = last(3, 4)
print(e, f, g, h)

local function withNil(...)
  return nil, 2, ...
end
local i, j, k, l = withNil(nil, 4)
print(i, j, k, l)

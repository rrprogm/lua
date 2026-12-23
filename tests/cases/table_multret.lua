local function values()
  return 2, 3, 4
end
local a = {1, values()}
print(a[1], a[2], a[3], a[4], #a)
local function f(...)
  local t = {0, ...}
  print(t[1], t[2], t[3], t[4], #t)
end
f(2, nil, 4)
local sparse = {1, 2, x = 3, [4] = 5}
print(sparse[1], sparse[2], sparse.x, sparse[4], #sparse)

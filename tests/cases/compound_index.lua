local t = {1}
local function tab()
  print("tab")
  return t
end
local function key()
  print("key")
  return 1
end
local function value()
  print("value")
  return 4
end
tab()[key()] += value()
print(t[1])

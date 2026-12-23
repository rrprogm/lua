local function key()
  print("key")
  return "x"
end
local function value()
  print("value")
  return 4
end
local t = {[key()] = value()}
print(t.x)
local duplicate = {x = 1, x = 2, [1] = 3, [1] = 4}
print(duplicate.x, duplicate[1], #duplicate)

local x = math.abs(-40)
local function outer(y)
  local function inner(z)
    return x + y + z
  end
  return inner(3)
end
print(outer(2))

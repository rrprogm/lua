local x = math.abs(-40)
local function get()
  return x
end
local function set(value)
  x = value
end
print(get())
set(50)
print(get())

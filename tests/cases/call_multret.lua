local function values()
  return nil, 2, nil
end
local function collect(...)
  print(...)
end
collect(1, values())
collect(values())
local function zero()
  return
end
collect(1, zero())
local function forward(...)
  collect(0, ...)
end
forward(nil, 2, nil)

local fs = {}
for i = 1, 3 do
  local function fact(n)
    if n <= 1 then return 1 end
    return n * fact(n - 1)
  end
  fs[i] = fact
end
print(fs[1](5), fs[2](4), fs[3](3))

for i = 1, 5 do
  if i == 2 or i == 4 then continue end
  print(i)
end
local j = 0
while j < 4 do
  j += 1
  if j == 2 then continue end
  print(j)
end
for k, v in ipairs({10, 20, 30}) do
  if k == 2 then continue end
  print(k, v)
end
local r = 0
repeat
  r += 1
  if r < 3 then continue end
  print(r)
until r >= 4

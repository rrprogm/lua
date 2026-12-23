local tag = 2
local t = {}
if tag == 0 then
	t[1] = "zero"
elseif tag == 2 then
	local value = "two"
	t[2] = value
elseif tag == 3 then
	t[3] = "three"
else
	t[4] = "other"
end
print(t[1], t[2], t[3], t[4])
local other = 4
if other == 0 then
	print("zero")
elseif other == 3 then
	print("three")
elseif other == 4 then
	print("four")
else
	print("other")
end

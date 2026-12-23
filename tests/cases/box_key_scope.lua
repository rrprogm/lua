local K = {}
if K.Checksum then
	for i = 1, 2 do
		local skipped = i
		print(skipped)
	end
end
local t = {}
for i = 1, 3 do
	local value = i * 2
	t[i] = value
end
for k, v in pairs(t) do
	print(k, v)
end
local state = 1
for i = 3, 5 do
	state = (state * 257 + 101) % 65536
	t[i] = state
end
print(t[1], t[2], t[3], t[4], t[5])

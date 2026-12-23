local t = {x = 2}
function t:f(a, ...)
  print(self.x, a, ...)
end
t:f(3, nil, 4)

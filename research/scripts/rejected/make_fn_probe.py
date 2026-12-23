import json,re
from pathlib import Path
base=Path('/tmp/luraph-work/instr39/deob.lua.harness.luau')
s=base.read_text()
ast=json.loads(Path('/tmp/luraph-work/speed_ast.json').read_text())['root']
source=Path('/tmp/luraph-work/samples/speed_obfuscated.lua').read_text()
lines=source.splitlines(keepends=True);starts=[];n=0
for line in lines:starts.append(n);n+=len(line)
def span(loc):
 m=re.match(r'(\d+),(\d+) - (\d+),(\d+)',loc);l1,c1,l2,c2=map(int,m.groups());return starts[l1-1]+c1,starts[l2-1]+c2
funcs=[]
def walk(x):
 if isinstance(x,dict):
  if x.get('type')=='AstExprFunction':funcs.append(x)
  for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(ast)
# Insert probes from the end of the source backwards.
insertions=[]
for fid,f in enumerate(funcs,1):
 a,b=span(f['location'])
 while a < b and not source.startswith('function', a): a += 1
 b += 1
 text=source[a:b]
 m=re.match(r'function\s*\([^)]*\)',text,re.S)
 if not m:continue
 args=[x.get('name') for x in f.get('args',[]) if x.get('name')]
 if f.get('vararg'):args.append('...')
 call='__fnprobe('+str(fid)+(','+','.join(args) if args else '')+');'
 insertions.append((a+m.end(),call))
for pos,call in sorted(insertions,reverse=True):source=source[:pos]+call+source[pos:]
# Replace the embedded source in the harness.
start_marker='local __SOURCE = [==[\n';end_marker=']==]\nlocal __CONFIG'
start=s.index(start_marker)+len(start_marker);end=s.index(end_marker,start)
s=s[:start]+source+s[end:]
# Probe implementation, using the existing target event count as a timeline marker.
marker='E.__dumpZ = function(z, buf, i, j, e'
pos=s.index(marker)
probe=r'''E.__fnprobe = function(id, ...)
	if #TR.targetEvents == 0 or #TR.targetEvents >= 25000 then return end
	local args = table.pack(...)
	local parts = { "\0FN", R.tostring(id), R.tostring(#TR.targetEvents), R.tostring(args.n) }
	for i = 1, args.n do
		local v = args[i]
		local tv = R.typeof(v)
		if tv == "buffer" then
			R.insert(parts, "b" .. R.tostring(buffer.len(v)) .. ":" .. R.tostring(TR.bid(v)))
		elseif tv == "table" then
			R.insert(parts, "t" .. R.tostring(TR.tabId(v)))
		elseif tv == "number" then
			R.insert(parts, "n" .. R.tostring(v))
		elseif tv == "string" then
			R.insert(parts, "s" .. R.tostring(#v))
		else
			R.insert(parts, tv)
		end
	end
	R.insert(TR.dumps, R.concat(parts, " "))
end
'''
s=s[:pos]+probe+s[pos:]
out=Path('/tmp/luraph-work/instr43');out.mkdir(exist_ok=True)
(out/'deob.lua.harness.luau').write_text(s)
print('functions',len(funcs),'insertions',len(insertions),'harness',len(s))

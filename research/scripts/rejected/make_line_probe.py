import json,re
from pathlib import Path
base=Path('/tmp/luraph-work/instr47/deob.lua.harness.luau');s=base.read_text()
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
insertions=[];line_map={}
for fid,f in enumerate(funcs,1):
 a,b=span(f['location'])
 while a<b and not source.startswith('function',a):a+=1
 insertions.append((a,fid,f['location']))
# Apply from the end, tracking original function IDs by source position.
for a,fid,loc in sorted(insertions,reverse=True):source=source[:a]+'\n'+source[a:]
# Compute new line for each function by counting newlines before its insertion in final source.
# Easier: derive from original position plus number of prior insertions.
for a,fid,loc in sorted(insertions):
 new_line=source[:a].count('\n')+1 # a is original offset, not final; fix below
# Build mapping by replaying insertions in forward order.
final=Path('/tmp/luraph-work/samples/speed_obfuscated.lua').read_text()
pos=0;new_line=1;mapping={}
for a,fid,loc in sorted(insertions):
 segment=final[pos:a];new_line+=segment.count('\n')
 # the inserted newline puts function on next line
 new_line+=1;mapping[str(fid)]={'line':new_line,'orig':loc,'offset':a}
 pos=a
# Replace embedded source.
start_marker='local __SOURCE = [==[\n';end_marker=']==]\nlocal __CONFIG'
start=s.index(start_marker)+len(start_marker);end=s.index(end_marker,start)
s=s[:start]+source+s[end:]
# Replace caller logger with line/name-rich version.
a=s.index('function TR.logCaller');b=s.index('\nend\n',a)+len('\nend\n')
logger=r'''function TR.logCaller(buf, nm, off)
	local n = buffer.len(buf)
	TR.callerWrites[n] = (TR.callerWrites[n] or 0) + 1
	if TR.callerWrites[n] > 30 then return end
	local parts = { "\0CALLER", R.tostring(n), R.tostring(nm), R.tostring(off), R.tostring(TR.callerWrites[n]) }
	for level = 1, 20 do
		local fn = debug.info(level, "f")
		if fn == nil then break end
		local name = TR.funcNames[fn] or "?"
		local line = debug.info(fn, "l")
		local fname = debug.info(fn, "n")
		R.insert(parts, R.tostring(level) .. "=" .. name .. "@" .. R.tostring(line) .. ":" .. R.tostring(fname))
	end
	R.insert(TR.dumps, R.concat(parts, " "))
end
'''
s=s[:a]+logger+s[b:]
out=Path('/tmp/luraph-work/instr51');out.mkdir(exist_ok=True);(out/'deob.lua.harness.luau').write_text(s)
Path('/tmp/luraph-work/instr51/function_lines.json').write_text(json.dumps(mapping,indent=2))
print('functions',len(funcs),'harness',len(s))

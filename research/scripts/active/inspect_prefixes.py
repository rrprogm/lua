from pathlib import Path
import json,collections
# parse events into read values and creates
def dec(x):
 if x.startswith('s'):
  try:return bytes.fromhex(x[1:]).decode('latin1')
  except:return x
 return x
def num(x):
 if x.startswith('n'):
  try:return int(x[1:])
  except:return None
 return None
events=[]
for line in Path('/tmp/luraph-work/instr56/trace.out').open(errors='replace'):
 if line.startswith('\0TARGET'):
  p=[dec(x) for x in line.rstrip('\n').split(' ')];events.append((int(p[1]),p[2:]))
reads=[]
for pos,(idx,p) in enumerate(events):
 if p[0]=='R' and len(p)>=5 and num(p[1])==620:reads.append((pos,idx,num(p[3]),num(p[4])))
runs=[];cur=[]
for r in reads:
 if cur and r[2]==cur[-1][2]+1:cur.append(r)
 else:
  if cur:runs.append(cur)
  cur=[r]
if cur:runs.append(cur)
sol=json.load(open('/tmp/luraph-work/general_block_solutions.json'))
by_start=collections.defaultdict(list)
for s in sol:by_start[s['start']].append(s)
copy=Path('/tmp/luraph-work/instr40/copy_source.bin').read_bytes()
rows=[]
for run in runs:
 rs=run[0][2];rl=len(run)
 # find write solution start within first 4
 for st,rsol in by_start.items():
  if 0<=st-rs<=4 and any(s['len']<=rl for s in rsol):
   L=rsol[0]['len'];prefix=bytes(v for _,_,off,v in run if rs<=off<st)
   # values at end beyond block
   suffix=bytes(v for _,_,off,v in run if off>=st+L)
   rows.append((st,L,rs,rl,prefix,suffix,rsol[:4]))
   break
print('aligned',len(rows))
for st,L,rs,rl,prefix,suffix,rsol in sorted(rows)[:80]:
 print(f'off={st:6d} L={L:5d} readstart={rs:6d} pre={prefix.hex()} suffix={suffix.hex()} copy_pre={copy[rs:st].hex()} sols={[(s["buffer_id"],s["y"],s["c0"],s["K"]) for s in rsol]}')
Path('/tmp/luraph-work/prefixes.json').write_text(json.dumps([{'start':r[0],'len':r[1],'read_start':r[2],'read_len':r[3],'prefix':r[4].hex(),'suffix':r[5].hex(),'solutions':r[6]} for r in rows],indent=2))

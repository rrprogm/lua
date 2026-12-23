from pathlib import Path
import json,collections,bisect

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
# use list positions, target index is not contiguous due filtering? it is contiguous mostly; use position
creates=[];reads=[]
for pos,(idx,p) in enumerate(events):
 if p[0]=='CREATE':creates.append((pos,idx,num(p[1]),num(p[2])))
 if p[0]=='R' and len(p)>=5 and num(p[1])==620:reads.append((pos,idx,num(p[3]),num(p[4])))
# group read runs by consecutive offsets
runs=[];cur=[]
for r in reads:
 if cur and r[2]==cur[-1][2]+1:cur.append(r)
 else:
  if cur:runs.append(cur)
  cur=[r]
if cur:runs.append(cur)
create_positions=[c[0] for c in creates]
solutions=json.load(open('/tmp/luraph-work/general_block_solutions.json'))
by_start=collections.defaultdict(list)
for s in solutions:by_start[s['start']].append(s)
rows=[]
for run in runs:
 L=len(run);start=run[0][2];firstpos=run[0][0];lastpos=run[-1][0]
 # nearest preceding create, and candidates with exact length
 ci=bisect.bisect_left(create_positions,firstpos)-1
 nearest=creates[ci] if ci>=0 else None
 # candidates for this source start, with create position before run
 cand=[]
 for s in by_start.get(start,[]):
  bid=s['buffer_id'];cc=[c for c in creates if c[2]==bid]
  if cc and cc[0][0]<firstpos:
   cand.append((bid,cc[0][1],s['y'],s['c0'],s['len']))
 rows.append({'start':start,'len':L,'first_event':run[0][1],'last_event':run[-1][1],'nearest_create':nearest,'candidates':cand})
print('read runs',len(runs),'with candidates',sum(bool(r['candidates']) for r in rows))
for r in rows:
 if r['len']>=20 or r['start'] in [134498,125176,20546,163869,189]:
  print('RUN',r['start'],r['len'],'event',r['first_event'],'nearest',r['nearest_create'],'candidates',r['candidates'][:20])
Path('/tmp/luraph-work/run_associations.json').write_text(json.dumps(rows,indent=2))

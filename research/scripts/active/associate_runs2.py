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
creates=[];reads=[];writes=[]
for pos,(idx,p) in enumerate(events):
 if p[0]=='CREATE':creates.append((pos,idx,num(p[1]),num(p[2])))
 if p[0]=='R' and len(p)>=5 and num(p[1])==620:reads.append((pos,idx,num(p[3]),num(p[4])))
 if p[0]=='W' and len(p)>=5 and num(p[1])==620:writes.append((pos,idx,num(p[3]),num(p[4])))
def runs_of(items,offidx):
 runs=[];cur=[]
 for r in items:
  if cur and r[offidx]==cur[-1][offidx]+1:cur.append(r)
  else:
   if cur:runs.append(cur)
   cur=[r]
 if cur:runs.append(cur)
 return runs
read_runs=runs_of(reads,2);write_runs=runs_of(writes,2)
create_positions=[c[0] for c in creates]
solutions=json.load(open('/tmp/luraph-work/general_block_solutions.json'))
by_start=collections.defaultdict(list)
for s in solutions:by_start[s['start']].append(s)
rows=[]
for rr in read_runs:
 rs=rr[0][2];rl=len(rr);firstpos=rr[0][0];lastpos=rr[-1][0]
 # matching write run starts within first 4 bytes and fits in read run
 candidates_w=[]
 for wr in write_runs:
  ws=wr[0][2];wl=len(wr)
  if 0<=ws-rs<=4 and wl<=rl and rs+rl>=ws+wl:
   candidates_w.append((ws,wl,wr[0][1],wr[-1][1]))
 # next create after read run, within 1000 positions; prefer length close to write length
 ci=bisect.bisect_right(create_positions,lastpos)
 nextcs=creates[ci:ci+5]
 cand=[]
 for ws,wl,we,we2 in candidates_w:
  for s in by_start.get(ws,[]):
   if s['len']!=wl:continue
   bid=s['buffer_id']
   for c in nextcs:
    if c[2]==bid:cand.append((bid,c[1],ws,wl,s['y'],s['c0'],c[3]))
 rows.append({'read_start':rs,'read_len':rl,'read_event':rr[0][1],'write_candidates':candidates_w,'next_creates':nextcs,'solutions':cand})
print('read runs',len(rows),'with solutions',sum(bool(r['solutions']) for r in rows))
for r in rows:
 if r['read_len']>=20 or r['read_start'] in [134496,125175,20545,163867,189]:
  print('READ',r['read_start'],r['read_len'],'event',r['read_event'],'writes',r['write_candidates'],'next',r['next_creates'],'sol',r['solutions'][:10])
Path('/tmp/luraph-work/run_associations2.json').write_text(json.dumps(rows,indent=2))

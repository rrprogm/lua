from pathlib import Path
import json,collections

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
creates=[(idx,num(p[1]),num(p[2])) for idx,p in events if p[0]=='CREATE']
# index events by position for efficient slices
rows=[]
for ci,(idx,bid,L) in enumerate(creates):
 prev=creates[ci-1][0] if ci else 0
 reads=[]
 for j,p in events:
  if j<=prev:continue
  if j>=idx:break
  if p[0]=='R' and len(p)>=5 and num(p[1])==620:
   reads.append((j,num(p[3]),num(p[4])))
 # group consecutive reads by offset, allowing event gaps
 runs=[];cur=[]
 for r in reads:
  if cur and r[1]==cur[-1][1]+1:cur.append(r)
  else:
   if cur:runs.append(cur)
   cur=[r]
 if cur:runs.append(cur)
 # candidate runs with length >= L, prioritize exact L and latest
 cand=[]
 for run in runs:
  if len(run)>=L:
   cand.append((len(run)==L,len(run),run[0][1],run[-1][1]+1,run[0][0],run[-1][0]))
 cand.sort(reverse=True)
 rows.append({'id':bid,'len':L,'create_event':idx,'prev_create':prev,'read_count':len(reads),'runs':[(len(r),r[0][1],r[-1][1]+1,r[0][0],r[-1][0]) for r in runs if len(r)>=max(1,L//2)],'candidates':cand[:5]})
print('mapped exact',sum(bool(r['candidates']) and r['candidates'][0][0] for r in rows),'of',len(rows))
for r in rows:
 if r['id'] in [621,622,635,637,645,648,669,674,681,765,1031,1216,1238,4954,5263,5308,5934] or (r['len']>=100 and r['candidates']):
  print(r)
Path('/tmp/luraph-work/source_range_map.json').write_text(json.dumps(rows,indent=2))

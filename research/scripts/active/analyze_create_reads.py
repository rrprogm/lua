from pathlib import Path
import collections,json

def dec(x):
 if x.startswith('s'):
  try:return bytes.fromhex(x[1:]).decode('latin1')
  except:return x
 return x
events=[]
for line in Path('/tmp/luraph-work/instr56/trace.out').open(errors='replace'):
 if not line.startswith('\0TARGET'):continue
 p=[dec(x) for x in line.rstrip('\n').split(' ')]
 # TARGET idx kind ...
 events.append((int(p[1]),p[2:]))
print('events',len(events))
# numeric parser defined above
def num(x):
 if x.startswith('n'):
  try:return int(x[1:])
  except:return None
 return None
creates=[]
for idx,p in events:
 if p[0]=='CREATE':creates.append((idx,num(p[1]),num(p[2])))
print('creates',len(creates),'first',creates[:10])
# For each create, reads of n620 until next create; summarize ranges and counts
rows=[]
for ci,(idx,bid,L) in enumerate(creates):
 end=creates[ci+1][0] if ci+1<len(creates) else 10**18
 reads=[];writes=[];fills=[]
 for j,p in events:
  if j<=idx:continue
  if j>=end:break
  if p[0]=='R' and len(p)>=5 and num(p[1])==620:
   reads.append((num(p[3]),num(p[4])))
  elif p[0]=='W' and len(p)>=5 and num(p[1])==620:
   writes.append((num(p[3]),num(p[4])))
  elif p[0]=='FILL' and len(p)>=5 and num(p[1])==620:fills.append(p)
 if reads:
  offsets=[x for x,v in reads]
  rows.append({'id':bid,'len':L,'create_event':idx,'next_create':end,'read_count':len(reads),'read_min':min(offsets),'read_max':max(offsets),'read_first':reads[:8],'read_last':reads[-8:],'write_count':len(writes),'fill_count':len(fills)})
print('creates with reads',len(rows))
for r in rows[:40]:print(r)
print('known IDs')
for id in [635,637,645,648,669,674,681,765,1031,1216,1238,4954,5263,5308,5934]:
 print(id,[r for r in rows if r['id']==id])
Path('/tmp/luraph-work/create_reads.json').write_text(json.dumps(rows,indent=2))

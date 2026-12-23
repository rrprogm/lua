from pathlib import Path
import pickle,collections,json,hashlib
rows=[]
for line in Path('/tmp/luraph-work/instr54/trace.out').open(errors='replace'):
 if not line.startswith('\0TARGET '):continue
 p=line.rstrip('\n').split(' ')
 # TARGET index kind ...; values are encoded by TR.evVal
 if len(p)<3:continue
 def dec(x):
  if x.startswith('s') and len(x)>1:
   try:return bytes.fromhex(x[1:]).decode('latin1')
   except:return x
  return x
 p=[dec(x) for x in p]
 kind=p[2]
 if kind not in ('W','FILL','NOTE','COPY'):continue
 rows.append((int(p[1]),p[2:]))
# buffer dumps in ID order
bufs=[]
for line in Path('/tmp/luraph-work/instr54/trace.out').open(errors='replace'):
 if line.startswith('\0BUFFER '):
  p=line.rstrip('\n').split(' ',2);bufs.append(bytes.fromhex(p[2]))
bylen=collections.defaultdict(list)
for i,b in enumerate(bufs):bylen[len(b)].append(i)
copy=Path('/tmp/luraph-work/instr40/copy_source.bin').read_bytes()
def num(x):
 if x.startswith('n'):
  try:return int(x[1:])
  except:return None
 return None
# reconstruct sequential write runs
ws=[]
for idx,p in rows:
 if p[0]=='W' and len(p)>=5 and num(p[1])==620:
  off=num(p[3]);val=num(p[4])
  if off is not None and val is not None:ws.append((idx,off,val))
runs=[];cur=[]
for w in ws:
 if cur and w[1]==cur[-1][1]+1:cur.append(w)
 else:
  if cur:runs.append(cur)
  cur=[w]
if cur:runs.append(cur)
inv133=pow(133,-1,256)
def ks(c0,n):
 c=c0;out=bytearray(n)
 for i in range(n):
  e=(15+133*c)&255;out[i]=e^135;c=e
 return bytes(out)
results=[];unmatched=[]
for r in runs:
 L=len(r);start=r[0][1];pre=bytes(v for _,_,v in r)
 candidates=bylen.get(L,[])
 matches=[]
 for bi in candidates:
  plain=bufs[bi]
  if L==0:continue
  e0=(pre[0]^plain[0])^135
  c0=((e0-15)*inv133)&255
  if bytes(a^b for a,b in zip(pre,ks(c0,L)))==plain:
   matches.append((bi,c0))
 if matches:
  diffs=bytes(a^b for a,b in zip(copy[start:start+L],pre))
  kset=sorted(set(diffs))
  for bi,c0 in matches:
   results.append({'start':start,'len':L,'event':r[0][0],'buffer_id':bi+1,'c0':c0,'xor_constants':kset,'pre_sha':hashlib.sha256(pre).hexdigest(),'plain_sha':hashlib.sha256(bufs[bi]).hexdigest()})
 else:
  unmatched.append({'start':start,'len':L,'event':r[0][0],'candidates':[i+1 for i in candidates], 'pre_sha':hashlib.sha256(pre).hexdigest()})
print('runs',len(runs),'matched runs',len(set(r['start'] for r in results)),'solutions',len(results),'unmatched',len(unmatched))
for r in sorted(results,key=lambda x:x['start']):
 print(f"off={r['start']:6d} len={r['len']:6d} buf={r['buffer_id']:4d} c0={r['c0']:3d} K={r['xor_constants']}")
print('UNMATCHED >=100')
for r in unmatched:
 if r['len']>=100:print(r)
Path('/tmp/luraph-work/all_block_solutions.json').write_text(json.dumps(results,indent=2))
Path('/tmp/luraph-work/unmatched_blocks.json').write_text(json.dumps(unmatched,indent=2))

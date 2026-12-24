import pickle, pathlib, collections, json, hashlib
rows=pickle.load(open('/tmp/luraph-work/instr41/target_events.pkl','rb'))
live=pathlib.Path('/tmp/luraph-work/instr4/live')
copy=pathlib.Path('/tmp/luraph-work/instr40/copy_source.bin').read_bytes()
bylen=collections.defaultdict(list)
for p in live.glob('*.bin'):
 if not p.name.startswith('14_'):bylen[p.stat().st_size].append(p)
def n(x):
 try:return int(str(x).lstrip('n'))
 except:return None
ws=[]
for i,v in rows:
 if v[0]=='W' and len(v)>4 and n(v[1])==620 and n(v[3]) is not None and n(v[4]) is not None:
  ws.append((i,n(v[3]),n(v[4])))
runs=[];cur=[]
for w in ws:
 if cur and w[1]==cur[-1][1]+1:cur.append(w)
 else:
  if cur:runs.append(cur)
  cur=[w]
if cur:runs.append(cur)

def keystream(c0,N):
 c=c0;out=[]
 for _ in range(N):
  E=(15+133*c)&255;out.append(E^135);c=E
 return bytes(out)
results=[]
for r in runs:
 L=len(r)
 if L<100 or L not in bylen:continue
 start=r[0][1]
 pre=bytes(v for _,_,v in r)
 candidates=bylen[L]
 for p in candidates:
  plain=p.read_bytes()
  hits=[]
  for c0 in range(256):
   if bytes(a^b for a,b in zip(pre,keystream(c0,L)))==plain:hits.append(c0)
  if not hits:continue
  diffs=bytes(a^b for a,b in zip(copy[start:start+L],pre))
  k=collections.Counter(diffs)
  results.append({'start':start,'len':L,'event':r[0][0],'live':p.name,'c0':hits,'xor_constant':k.most_common(3),'xor_unique':len(k),'pre_sha':hashlib.sha256(pre).hexdigest(),'plain_sha':hashlib.sha256(plain).hexdigest()})
  print(results[-1])
print('TOTAL',len(results))
pathlib.Path('/tmp/luraph-work/block_solutions.json').write_text(json.dumps(results,indent=2))

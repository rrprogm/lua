from pathlib import Path
import json,collections,hashlib
# Load target writes and buffers
ws=[]
for line in Path('/tmp/luraph-work/instr54/trace.out').open(errors='replace'):
 if not line.startswith('\0TARGET'):continue
 p=line.rstrip('\n').split(' ')
 def dec(x):
  if x.startswith('s'):
   try:return bytes.fromhex(x[1:]).decode('latin1')
   except:return x
  return x
 p=[dec(x) for x in p]
 if len(p)>5 and p[2]=='W' and p[3]=='n620':ws.append((int(p[1]),int(p[5][1:]),int(p[6][1:])))
runs=[];cur=[]
for w in ws:
 if cur and w[1]==cur[-1][1]+1:cur.append(w)
 else:
  if cur:runs.append(cur)
  cur=[w]
if cur:runs.append(cur)
bufs=[]
for line in Path('/tmp/luraph-work/instr54/trace.out').open(errors='replace'):
 if line.startswith('\0BUFFER '):
  p=line.rstrip('\n').split(' ',2);bufs.append(bytes.fromhex(p[2]))
bylen=collections.defaultdict(list)
for i,b in enumerate(bufs):bylen[len(b)].append(i)
copy=Path('/tmp/luraph-work/instr40/copy_source.bin').read_bytes();inv=pow(133,-1,256)
def ks(c,n,y):
 out=bytearray(n)
 for i in range(n):e=(15+133*c)&255;out[i]=e^y;c=e
 return bytes(out)
results=[];unmatched=[]
for r in runs:
 L=len(r);start=r[0][1];pre=bytes(v for _,_,v in r)
 if L<2:continue
 candidates=bylen.get(L,[])
 matches=[]
 for bi in candidates:
  plain=bufs[bi];D=bytes(a^b for a,b in zip(pre,plain))
  # y candidates satisfying first transition
  for y in range(256):
   e0=D[0]^y
   if ((15+133*e0)&255)!=(D[1]^y):continue
   c0=((e0-15)*inv)&255
   if bytes(a^b for a,b in zip(pre,ks(c0,L,y)))==plain:
    matches.append((bi,y,c0))
 if matches:
  Kset=sorted(set(a^b for a,b in zip(copy[start:start+L],pre)))
  for bi,y,c0 in matches:
   results.append({'start':start,'len':L,'event':r[0][0],'buffer_id':bi+1,'y':y,'c0':c0,'K':Kset,'plain_sha':hashlib.sha256(bufs[bi]).hexdigest()})
 else:unmatched.append({'start':start,'len':L,'event':r[0][0],'candidates':[i+1 for i in candidates]})
print('runs',len(runs),'matched',len(set(r['start'] for r in results)),'solutions',len(results),'unmatched',len(unmatched))
print('y counts',collections.Counter(r['y'] for r in results))
for r in sorted(results,key=lambda x:(x['start'],x['buffer_id'])):
 print(f"off={r['start']:6d} len={r['len']:6d} buf={r['buffer_id']:4d} y={r['y']:3d} c={r['c0']:3d} K={r['K']}")
print('UNMATCHED >=20')
for r in unmatched:
 if r['len']>=20:print(r['start'],r['len'],len(r['candidates']),r['candidates'][:20])
Path('/tmp/luraph-work/general_block_solutions.json').write_text(json.dumps(results,indent=2))
Path('/tmp/luraph-work/general_unmatched_blocks.json').write_text(json.dumps(unmatched,indent=2))

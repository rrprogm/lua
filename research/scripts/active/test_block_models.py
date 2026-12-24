from pathlib import Path
import json,collections
# load runs and buffers using helpers from solve script without executing it
# parse target writes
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
copy=Path('/tmp/luraph-work/instr40/copy_source.bin').read_bytes();inv=pow(133,-1,256)
def ks(c,n,xor=135):
 out=[]
 for _ in range(n):e=(15+133*c)&255;out.append(e^xor);c=e
 return bytes(out)
def test(start,L,id):
 r=next(r for r in runs if r[0][1]==start and len(r)==L)
 pre=bytes(v for _,_,v in r);plain=bufs[id-1];cop=copy[start:start+L]
 K=cop[0]^pre[0]
 assert bytes(a^b for a,b in zip(cop,pre))==bytes([K])*L
 print('\n',start,L,'id',id,'K',K)
 for base_name,base in [('copy',cop),('pre',pre)]:
  for useK in [0,1]:
   for bx in [0,135]:
    # plain = base XOR (useK*K) XOR (E xor bx)
    e0=base[0]^plain[0]^(K if useK else 0)^bx
    c0=((e0-15)*inv)&255
    out=bytes(a^(K if useK else 0)^b for a,b in zip(base,ks(c0,L,bx)))
    diff=sum(a!=b for a,b in zip(out,plain))
    if diff==0 or diff<L*.1:print(base_name,'useK',useK,'bx',bx,'c0',c0,'diff',diff)
    # print best
    if (base_name=='copy' and useK==0 and bx==135):print(' default diff',diff,'c0',c0)
for z in [(134498,794,635),(125176,100,674),(20546,104,765),(163869,33,4861),(32113,1028,1216),(5771,8556,4954),(44566,62522,1031)]:test(*z)

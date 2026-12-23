from pathlib import Path
import json,collections
b=Path('/tmp/luraph-work/instr40/copy_source.bin').read_bytes()
sol=json.load(open('/tmp/luraph-work/general_block_solutions.json'))
# unique blocks
blocks={}
for s in sol:blocks.setdefault((s['start'],s['len']),[]).append(s)
def varint(pos):
 v=0;shift=0;p=pos
 while p<len(b) and p-pos<10:
  x=b[p];p+=1;v|=(x&127)<<shift
  if not x&128:return v,p
  shift+=7
 return None,p
headers={}
for (start,L),rs in blocks.items():
 candidates=[]
 for hs in range(max(0,start-6),start):
  v,end=varint(hs+1)
  if v==L and end==start:candidates.append((hs,b[hs:start].hex()))
 headers[(start,L)]=candidates
ordered=sorted(blocks)
for i,key in enumerate(ordered):
 start,L=key;end=start+L
 nextstart=ordered[i+1][0] if i+1<len(ordered) else len(b)
 gap=b[end:nextstart]
 hs=headers[key]
 if i<50 or len(gap)>100:
  print(f'{i:3d} off={start:6d} L={L:5d} header={hs} end={end:6d} next={nextstart:6d} gap={len(gap):5d} gaphex={gap[:80].hex()}')
print('header candidate counts',collections.Counter(len(v) for v in headers.values()))
print('gap total',sum((ordered[i+1][0] if i+1<len(ordered) else len(b))-(s+L) for i,(s,L) in enumerate(ordered)))

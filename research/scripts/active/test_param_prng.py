import json
x=json.load(open('/tmp/luraph-work/all_block_solutions.json'))
for r in x:r['K']=r['xor_constants'][0]
orders={
 'event':sorted(x,key=lambda r:r['event']),
 'offset':sorted(x,key=lambda r:r['start']),
 'buffer':sorted(x,key=lambda r:r['buffer_id']),
}
seqs={}
for on,rows in orders.items():
 seqs[on+'_K']=[r['K'] for r in rows]
 seqs[on+'_c']=[r['c0'] for r in rows]
 seqs[on+'_interleave']=[v for r in rows for v in (r['K'],r['c0'])]
 seqs[on+'_interleave_rev']=[v for r in rows for v in (r['c0'],r['K'])]

def test(seq,mod,mul,add,when,part,maxn=6):
 # return seed hits matching first maxn outputs; state update variants
 n=len(seq);m=min(maxn,n)
 hits=[]
 for seed in range(mod):
  s=seed;ok=True
  for i in range(m):
   if when=='before':s=(s*mul+add)%mod
   v=(s&255) if part=='low' else (s>>8)&255 if part=='high' else ((s&255)^(s>>8)&255)
   if when=='after':s=(s*mul+add)%mod
   if v!=seq[i]:ok=False;break
  if ok:hits.append(seed)
 return hits
for mod,mul,add in [(65536,257,101),(65535,257,101),(65536,257,101),(65536,257,101)]:
 for when in ['before','after']:
  for part in ['low','high','xor']:
   for name,seq in seqs.items():
    hits=test(seq,mod,mul,add,when,part,5)
    if hits:print('HIT',mod,mul,add,when,part,name,hits[:20])
print('done')

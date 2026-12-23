import sys,json,time,traceback
from pathlib import Path
plugin=Path('/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator/Deobfuscator/deobf')
sys.path.insert(0,str(plugin))
sys.path.insert(0,str(plugin/'obfuscators'/'luraph_v15'))
import devirt
src='/tmp/luraph-work/samples/speed_obfuscated.lua'
dump='/tmp/luraph-work/ref_speed_deob.lua.protos.json'
raw=json.loads(Path(dump).read_text())
keys=[]
for k,v in raw['protos'].items():
 m=v.get('__maker')
 if isinstance(m,dict):m=m.get('s')
 if m and '529101' in bytes.fromhex(m).decode('latin1'):
  keys.append(k)
print('keys',keys,flush=True)
t=time.time(); prog=devirt.Program(src,dump)
print('program loaded',time.time()-t,flush=True)
for k in keys:
 t=time.time()
 try:
  s0,order,lf=prog.lift_raw(k,limit=10000)
  modes=sorted(set(kn[0] for kn,node in order),key=str)
  print('KEY',k,'entry',s0.mode,s0.pc,'nodes',len(order),'modes',modes,'time',round(time.time()-t,2),flush=True)
  # save a compact raw rendering for modes of interest
  if any(str(m)=='52' for m in modes):
   with open('/tmp/luraph-work/raw_'+str(k)+'.txt','w') as f:
    f.write('-- proto %s entry %s:%s\n'%(k,s0.mode,s0.pc))
    for kn,node in sorted(order,key=lambda kn:kn[0][1]):
     f.write('[%s:%d d%d]\n'%(kn[0],kn[1],kn[2]))
     if getattr(node,'error',None):f.write('  !! '+str(node.error)+'\n')
     for line in devirt.fmt_node(node,'  '):f.write(line+'\n')
 except Exception as e:
  print('ERR',k,type(e).__name__,str(e)[:300],'time',round(time.time()-t,2),flush=True)

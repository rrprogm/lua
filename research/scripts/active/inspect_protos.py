import sys,json
from pathlib import Path
plugin=Path('/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator/Deobfuscator/deobf')
sys.path.insert(0,str(plugin));sys.path.insert(0,str(plugin/'obfuscators'/'luraph_v15'))
import devirt
prog=devirt.Program('/tmp/luraph-work/samples/speed_obfuscated.lua','/tmp/luraph-work/ref_speed_deob.lua.protos.json')
for k,cap in prog.dump.protos.items():
 m=cap.get('__maker')
 if isinstance(m,bytes):m=m.decode('latin1')
 if not m or '529101' not in m:continue
 try:
  vm=prog.vm_of(cap); p=vm.proto_of(cap)
  print('\nKEY',k,'capkeys',list(cap.keys())[:10],'proto',type(p), 'len',len(p.h) if hasattr(p,'h') else '?')
  if hasattr(p,'h'):
   for name,t in p.h.items():
    if hasattr(t,'h'):
     vals=list(t.h.items())[:8]
     print(' ',name,'len',len(t.h),'first',vals)
    else: print(' ',name,type(t),str(t)[:100])
 except Exception as e:print('ERR',k,e)

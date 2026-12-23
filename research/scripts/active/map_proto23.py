import sys
from pathlib import Path
plugin=Path('/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator/Deobfuscator/deobf')
sys.path.insert(0,str(plugin));sys.path.insert(0,str(plugin/'obfuscators'/'luraph_v15'))
import devirt
prog=devirt.Program('/tmp/luraph-work/samples/speed_obfuscated.lua','/tmp/luraph-work/ref_speed_deob.lua.protos.json')
cap=prog.dump.protos['23'];vm=prog.vm_of(cap)
print('maker args',[(a['name'],a['location']) for a in vm.maker['args']])
print('maker decls',vm.maker_decls)
print('vm attrs', [x for x in dir(vm) if not x.startswith('_')])
p=vm.proto_of(cap)
for i,t in p.h.items():
 if hasattr(t,'h'):
  print('FIELD',i,'len',len(t.h),'values',[(k,devirt.fmt_any(v)) for k,v in list(t.h.items())[:20]])
 else:print('FIELD',i,'scalar',devirt.fmt_any(t))

import sys,json
from pathlib import Path
plugin=Path('/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator/Deobfuscator/deobf')
sys.path.insert(0,str(plugin));sys.path.insert(0,str(plugin/'obfuscators'/'luraph_v15'))
import devirt
prog=devirt.Program('/tmp/luraph-work/samples/speed_obfuscated.lua','/tmp/luraph-work/ref_speed_deob.lua.protos.json')
p=prog.vm_of(prog.dump.protos['23']).proto_of(prog.dump.protos['23'])
out={}
for i in [17,19,21,25,26,27,30]:
 t=p.h[i]
 if hasattr(t,'h'):
  out[str(i)]={str(k):(v if isinstance(v,(int,float,str,bool)) or v is None else devirt.fmt_any(v)) for k,v in t.h.items()}
 else:out[str(i)]=devirt.fmt_any(t)
Path('/tmp/luraph-work/proto23_arrays.json').write_text(json.dumps(out))
print('wrote', {k:len(v) if isinstance(v,dict) else v for k,v in out.items()})

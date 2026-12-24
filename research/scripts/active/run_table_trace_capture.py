import os,sys
root='/tmp/luraph-work/larp-read/deobf'
sys.path.insert(0,root)
sys.path.insert(0,root+'/obfuscators/luraph_v15')
import harness
from obfuscators.luraph_v15 import driver
sample='/workspace/github__caomod2077__Deobfuscator-Luraph-V15/sample/+1 Speed Keyboard Escape.lua'
s=open(sample,encoding='latin-1').read()
path='/tmp/luraph-work/table_trace_source.lua'
open(path,'w',encoding='latin-1',newline='').write(s)
try:
    s=driver.patch_entries(s,path)
except Exception as e:
    print('patch entries',repr(e))
s=driver.patch_spin(s)
cfg={'time_budget':120,'executor':'Wave','spin':24,'devirt':False,'heartbeat':False}
body,err=harness.run_once(harness.find_luau(),s,cfg,'/tmp/luraph-work/table_trace_harness.luau',300,True)
open('/tmp/luraph-work/table_trace_body.txt','w').write(body or '')
open('/tmp/luraph-work/table_trace_raw.txt','w').write(harness.LAST_RAW[0])
text=harness.LAST_RAW[0]
print('err',err,'body',len(body or ''),'raw',len(text))
for tag in ['BUFREAD32','BUFREAD8','BUFWRITE32','BUF_COPY','VM_WALK_TABLE']:
    lines=[x for x in text.splitlines() if x.startswith(tag)]
    print(tag,len(lines))
    for x in lines[:3]: print(x[:500])

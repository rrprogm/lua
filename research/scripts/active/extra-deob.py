import subprocess,pathlib,os,concurrent.futures
names=['repeat','negative-for','ifexpr','global-recur','multiassign','four-args','bool-table','shadow','global-assign']
def one(item):
 name,tool=item; out=f'/tmp/luraph-work/extra-{name}-obf.lua'; dec=f'/tmp/luraph-work/extra-{name}-{tool}.lua'
 try:
  if tool=='larp':
   cmd=['python3','deob.py',out,'-o',dec,'--obfuscator','luraph_v15'];cwd='/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator/Deobfuscator/deobf';env=dict(os.environ,DEVIRT_LOADERS='1')
  else:
   cmd=['node','deob.js',out,'-o',dec];cwd='/workspace/github__caomod2077__Deobfuscator-Luraph-V15';env=os.environ
  r=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=120)
  text=pathlib.Path(dec).read_text() if pathlib.Path(dec).exists() else ''
  return name,tool,r.returncode,'nil[' in text or 'upv' in text or 'THISWAS' in text,text[-250:]
 except subprocess.TimeoutExpired: return name,tool,'TIMEOUT',False,''
items=[(n,t) for n in names for t in ('larp','cao')]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
 for result in ex.map(one,items): print(result,flush=True)

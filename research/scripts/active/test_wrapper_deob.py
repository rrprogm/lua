import subprocess,pathlib,os
for name in ['nested-add','nested-capture','nested-recur']:
 out=f'/tmp/luraph-work/{name}-wrapper.lua'; dec=f'/tmp/luraph-work/{name}-wrapper-out.lua'
 try:
  d=subprocess.run(['python3','deob.py',out,'-o',dec,'--obfuscator','luraph_v15'],cwd='/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator/Deobfuscator/deobf',env=dict(os.environ,DEVIRT_LOADERS='1',DEVIRT_TB='1'),capture_output=True,text=True,timeout=90)
  print('====',name,'RC',d.returncode,flush=True); print('\n'.join((d.stdout+d.stderr).splitlines()[-12:]),flush=True)
  if pathlib.Path(dec).exists(): print(pathlib.Path(dec).read_text()[-1800:],flush=True)
 except subprocess.TimeoutExpired: print(name,'TIMEOUT',flush=True)

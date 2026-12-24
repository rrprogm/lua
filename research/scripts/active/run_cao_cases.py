import subprocess,pathlib
names=['arith','table','for','if','call','while','logic']
for name in names:
 out=f'/tmp/luraph-work/case-{name}-obf.lua'; dec=f'/tmp/luraph-work/case-{name}-cao.lua'
 try:
  d=subprocess.run(['node','deob.js',out,'-o',dec],cwd='/workspace/github__caomod2077__Deobfuscator-Luraph-V15',capture_output=True,text=True,timeout=45)
  print(name,'RC',d.returncode,' | '.join((d.stdout+d.stderr).splitlines()[-4:]),flush=True)
  if pathlib.Path(dec).exists(): print('OUT',pathlib.Path(dec).read_text()[-350:],flush=True)
 except subprocess.TimeoutExpired: print(name,'TIMEOUT',flush=True)

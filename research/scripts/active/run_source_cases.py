import os, subprocess, pathlib, sys
root='/workspace/github__rrprogm__lua'; ast='/tmp/luraph-work/luau-src/build/luau-ast'; luau='/tmp/luraph-work/luau-src/build/luau'
cases={
'arith':'local x=6 local y=7 return x*y\n',
'table':'local t={a=1,[2]="x",3} return t.a\n',
'for':'local x=0 for i=1,3 do x=x+i end return x\n',
'if':'local x=2 if x<3 then return 42 else return 0 end\n',
'call':'return math.abs(-42)\n',
'while':'local x=0 while x<4 do x=x+1 end return x\n',
'logic':'local x=false local y=x or 42 return y\n',
}
for name,src in cases.items():
 p=f'/tmp/luraph-work/case-{name}.lua'; out=f'/tmp/luraph-work/case-{name}-obf.lua'; dec=f'/tmp/luraph-work/case-{name}-dec.lua'
 pathlib.Path(p).write_text(src); env=dict(os.environ,LUAU_AST=ast)
 c=subprocess.run(['python3','-m','obfuscator',p,'-o',out],cwd=root,env=env,capture_output=True,text=True)
 if c.returncode: print(name,'COMPILE_FAIL',c.stdout,c.stderr,flush=True); continue
 try: r=subprocess.run([luau,out],capture_output=True,text=True,timeout=5)
 except subprocess.TimeoutExpired: print(name,'LUau_TIMEOUT',flush=True); continue
 print(name,'LUau',r.returncode,r.stdout.strip(),r.stderr.strip(),flush=True)
 try:
  d=subprocess.run(['python3','deob.py',out,'-o',dec,'--obfuscator','luraph_v15'],cwd='/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator/Deobfuscator/deobf',env=dict(os.environ,DEVIRT_LOADERS='1'),capture_output=True,text=True,timeout=45)
  print(name,'DEOB',d.returncode,' | '.join((d.stdout+d.stderr).splitlines()[-3:]),flush=True)
  if pathlib.Path(dec).exists(): print('OUT',pathlib.Path(dec).read_text()[-500:],flush=True)
 except subprocess.TimeoutExpired: print(name,'DEOB_TIMEOUT',flush=True)

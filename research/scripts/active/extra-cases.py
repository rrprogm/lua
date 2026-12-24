import os,subprocess,pathlib
cases={
'repeat':'local x=0 repeat x+=1 until x>=3 print(x)\n',
'negative-for':'local s=0 for i=3,1,-1 do s+=i end print(s)\n',
'ifexpr':'local x=true local y=if x then 42 else 0 print(y)\n',
'global-recur':'function fact(n) if n<=1 then return 1 end return n*fact(n-1) end print(fact(5))\n',
'multiassign':'local function f() return 20,22 end local a,b=f() print(a+b)\n',
'four-args':'local function f(a,b,c,d) return a+b+c+d end print(f(1,2,3,4))\n',
'bool-table':'local t={[false]="no",x=1} print(t[false],t.x)\n',
'shadow':'local x=40 do local x=2 print(x) end print(x)\n',
'global-assign':'g=42 print(g)\n',
}
root='/workspace/github__rrprogm__lua'; ast='/tmp/luraph-work/luau-src/build/luau-ast'; luau='/tmp/luraph-work/luau-src/build/luau'
for name,src in cases.items():
 p=f'/tmp/luraph-work/extra-{name}.lua';out=f'/tmp/luraph-work/extra-{name}-obf.lua';pathlib.Path(p).write_text(src)
 c=subprocess.run(['python3','-m','obfuscator',p,'-o',out,'--no-randomize'],cwd=root,env=dict(os.environ,LUAU_AST=ast),capture_output=True,text=True)
 if c.returncode: print(name,'COMPILE_FAIL',c.stderr.splitlines()[-1],flush=True);continue
 a=subprocess.run([luau,p],capture_output=True,text=True,timeout=5);b=subprocess.run([luau,out],capture_output=True,text=True,timeout=5)
 print(name,'ORIG',a.returncode,repr(a.stdout),'OBF',b.returncode,repr(b.stdout),b.stderr.splitlines()[-1:] if b.returncode else '',flush=True)

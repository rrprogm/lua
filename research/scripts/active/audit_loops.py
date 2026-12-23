import os,sys,subprocess
ROOT='/workspace/github__rrprogm__lua';sys.path.insert(0,ROOT)
from obfuscator.compiler import compile_file
from obfuscator.emitter_v2 import emit_program
LUAU='/tmp/luraph-work/luau-src/build/luau';AST='/tmp/luraph-work/luau-src/build/luau-ast'
cases={
'assign_varargs_valid':'local function f(...) local a,b,c,d=f(...) print(a,b,c,d) end f(1,nil,3)',
'loop_local_capture':'local fs={} for i=1,3 do local y=i*2 fs[i]=function() return y end end print(fs[1](),fs[2](),fs[3]())',
'loop_local_mutation':'local fs={} for i=1,3 do local y=i fs[i]=function() y+=1 return y end end print(fs[1](),fs[1](),fs[2](),fs[3]())',
'loop_local_recursive':'local fs={} for i=1,3 do local function fact(n) if n<=1 then return 1 end return n*fact(n-1) end fs[i]=fact end print(fs[1](5),fs[2](4),fs[3](3))',
'generic_local_capture':'local fs={} for k,v in ipairs({4,5,6}) do local y=v*2 fs[k]=function() return y end end print(fs[1](),fs[2](),fs[3]())',
'numeric_assignment_control':'for i=1,3 do print(i);i=99 end',
'generic_assignment_control':'for k,v in ipairs({10,20,30}) do print(k,v);k=99;v=99 end',
'nested_loop_local':'local fs={} for i=1,2 do for j=1,2 do local y=i*10+j fs[i*10+j]=function() return y end end end print(fs[11](),fs[12](),fs[21](),fs[22]())',
'table_string_keys_valid':'local t={["a\\\"b"]=1,["a]b"]=2} print(t["a\\\"b"],t["a]b"])',
}
for name,source in cases.items():
 path='/tmp/luraph-work/loop_'+name+'.lua';open(path,'w').write(source+'\n')
 try:
  a=subprocess.run([LUAU,path],capture_output=True,text=True,timeout=10)
  p=compile_file(path,AST);op='/tmp/luraph-work/loop_'+name+'_obf.lua';open(op,'w').write(emit_program(p))
  b=subprocess.run([LUAU,op],capture_output=True,text=True,timeout=10)
  print('%-32s %s original=%r obf=%r err=%s'%(name,'PASS' if a.returncode==b.returncode and a.stdout==b.stdout and a.returncode==0 else 'FAIL',a.stdout,b.stdout,b.stderr[-300:]))
 except Exception as e: print(name,'ERROR',type(e).__name__,e)

import os,sys,subprocess,concurrent.futures
ROOT='/workspace/github__rrprogm__lua';sys.path.insert(0,ROOT)
from obfuscator.compiler import compile_file
from obfuscator.emitter_v2 import emit_program
LUAU='/tmp/luraph-work/luau-src/build/luau';AST='/tmp/luraph-work/luau-src/build/luau-ast'
cases=['expr_interpolated','table_multret','loop_capture','call_multret','global_collision']
variants={
'linear':{'balanced':False},
'plaintext':{'encrypt':False},
'no_self_modifying':{'self_modifying':False},
'no_lazy_strings':{'lazy_strings':False},
'no_anti_tamper':{'anti_tamper':False},
'no_randomize':{'randomize':False},
'linear_randomized':{'balanced':False,'randomize':True},
}
def run(item):
 case,variant=item
 path='/workspace/github__rrprogm__lua/tests/cases/'+case+'.lua'
 original=subprocess.run([LUAU,path],capture_output=True,text=True,timeout=15)
 program=compile_file(path,AST)
 src=emit_program(program,anti_devirt=True,**variants[variant])
 op='/tmp/luraph-work/variant_%s_%s.lua'%(case,variant);open(op,'w').write(src)
 produced=subprocess.run([LUAU,op],capture_output=True,text=True,timeout=15)
 ok=original.returncode==produced.returncode and original.stdout==produced.stdout and original.returncode==0
 return case,variant,ok,original,produced
items=[(c,v) for c in cases for v in variants]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: results=list(pool.map(run,items))
for case,variant,ok,a,b in results:
 print('%-24s %-20s %s'%(case,variant,'PASS' if ok else 'FAIL'))
 if not ok: print('  original',a.returncode,repr(a.stdout),a.stderr[-200:],'produced',b.returncode,repr(b.stdout),b.stderr[-500:])
print('total',len(results),'failures',sum(not x[2] for x in results))

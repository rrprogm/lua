import os,sys,subprocess,concurrent.futures
ROOT='/workspace/github__rrprogm__lua';sys.path.insert(0,ROOT)
from obfuscator.compiler import compile_file
from obfuscator.emitter_v2 import emit_program
AST='/tmp/luraph-work/luau-src/build/luau-ast';LUAU='/tmp/luraph-work/luau-src/build/luau'
LARP='/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator';CAO='/workspace/github__caomod2077__Deobfuscator-Luraph-V15'
cases=['expr_interpolated','table_multret','loop_capture','call_multret','global_collision']
def run(item):
 case,mode=item
 path=ROOT+'/tests/cases/'+case+'.lua';program=compile_file(path,AST)
 src=emit_program(program,balanced=(mode!='linear'))
 op='/tmp/luraph-work/deob_%s_%s.lua'%(case,mode);open(op,'w').write(src)
 env=os.environ.copy();env['DEVIRT_LOADERS']='1' if mode=='loaders' else '0'
 out1=op+'.larp';out2=op+'.cao'
 a=subprocess.run(['python3',LARP+'/Deobfuscator/deobf/deob.py',op,'-o',out1,'--obfuscator','luraph_v15'],cwd=LARP+'/Deobfuscator/deobf',env=env,capture_output=True,text=True,timeout=240)
 b=subprocess.run(['node',CAO+'/deob.js',op,'-o',out2,'--timeout','120'],cwd=CAO,capture_output=True,text=True,timeout=240)
 texts=[open(x).read() if os.path.exists(x) else '' for x in (out1,out2)]
 markers=[m for text in texts for m in text.splitlines() if any(y in m for y in ('devirt:','Unsupported:','WalkIncomplete'))]
 ok=a.returncode==0 and b.returncode==0 and not markers
 return case,mode,ok,a.returncode,b.returncode,markers,texts
items=[(c,m) for c in cases for m in ('linear','loaders')]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(run,items))
for case,mode,ok,arc,brc,markers,texts in results:
 print('%-24s %-8s %s larp=%d cao=%d'%(case,mode,'PASS' if ok else 'FAIL',arc,brc))
 for m in markers:print('  '+m)
 if not ok:
  for text in texts:print(text[-1500:])
print('total',len(results),'failures',sum(not x[2] for x in results))

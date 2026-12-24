import os,subprocess,concurrent.futures
ROOT='/workspace/github__rrprogm__lua';env=os.environ.copy();env.update({'LUAU_AST':'/tmp/luraph-work/luau-src/build/luau-ast','LUAU_BIN':'/tmp/luraph-work/luau-src/build/luau','LARPCORRUPT':'/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator','CAOMOD2077':'/workspace/github__caomod2077__Deobfuscator-Luraph-V15'})
names=['loop_local_capture','loop_local_mutation','loop_local_recursive','generic_local_capture','numeric_assignment_control','generic_assignment_control','nested_loop_local','assign_varargs_valid']
def run(name):
 p=subprocess.run(['python3','tests/roundtrip.py','/tmp/luraph-work/loop_'+name+'.lua'],cwd=ROOT,env=env,capture_output=True,text=True,timeout=240)
 text=p.stdout+p.stderr
 markers=[x for x in text.splitlines() if any(y in x for y in ('devirt:','Unsupported:','Traceback','RESULT: FAIL','error("'))]
 return name,p.returncode,markers,text
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool: results=list(pool.map(run,names))
for name,rc,markers,text in results:
 print('%-32s rc=%d %s'%(name,rc,'OK' if not markers else 'MARKERS'))
 for m in markers:print('  '+m)
 if markers:print(text[-3000:])

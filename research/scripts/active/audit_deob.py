import os, subprocess, concurrent.futures
ROOT='/workspace/github__rrprogm__lua'
env=os.environ.copy()
env.update({
 'LUAU_AST':'/tmp/luraph-work/luau-src/build/luau-ast',
 'LUAU_BIN':'/tmp/luraph-work/luau-src/build/luau',
 'LARPCORRUPT':'/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator',
 'CAOMOD2077':'/workspace/github__caomod2077__Deobfuscator-Luraph-V15',
})
names=['group_arith','group_call','group_vararg','interp','interp_types','type_assert','continue_numeric','continue_while','continue_generic','continue_repeat','repeat_scope','table_basic','table_call_last','table_call_middle','table_vararg','table_only_call','table_record_after_call','table_general_order','compound_index','method_def','global_func','vararg_mid','type_alias','export_type']
def run(name):
 p=subprocess.run(['python3','tests/roundtrip.py','/tmp/luraph-work/audit_'+name+'.lua'],cwd=ROOT,env=env,capture_output=True,text=True,timeout=240)
 text=p.stdout+p.stderr
 markers=[line for line in text.splitlines() if any(x in line for x in ('devirt:','Unsupported:','Traceback','RESULT: FAIL','error("'))]
 return name,p.returncode,markers,text
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 results=list(pool.map(run,names))
for name,rc,markers,text in results:
 print('%-28s rc=%d %s'%(name,rc,'OK' if not markers else 'MARKERS'))
 for line in markers: print('  '+line)
 if markers:
  print(text[-2500:])

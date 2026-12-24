import os, sys, tempfile, subprocess, traceback
ROOT='/workspace/github__rrprogm__lua'
sys.path.insert(0, ROOT)
from obfuscator.compiler import compile_file
from obfuscator.emitter_v2 import emit_program
LUAU='/tmp/luraph-work/luau-src/build/luau'
AST='/tmp/luraph-work/luau-src/build/luau-ast'
cases={
'group_arith': 'local x=(1+2)*3 print(x)',
'group_call': 'local function f() return 1,2 end local a,b=(f()) print(a,b)',
'group_vararg': 'local function f(...) local a,b=(...) print(a,b) end f(3,4)',
'interp': 'local x=2 local y="a" print(`hello {x} {y}!`)',
'interp_types': 'local x=nil print(`x={x} b={true} n={12.5}`)',
'type_assert': 'local x=1 print(x :: number)',
'continue_numeric': 'for i=1,5 do if i==2 or i==4 then continue end print(i) end',
'continue_while': 'local i=0 while i<5 do i+=1 if i==2 then continue end print(i) end',
'continue_generic': 'for k,v in ipairs({10,20,30}) do if k==2 then continue end print(k,v) end',
'continue_repeat': 'local i=0 repeat i+=1 if i<3 then continue end print(i) until i>=4',
'repeat_scope': 'local x=0 repeat local y=2 x+=y until x>3 print(x)',
'repeat_shadow': 'local y=10 repeat local y=2 print(y) until true print(y)',
'table_basic': 'local t={1,2,x=3,[4]=5} print(t[1],t[2],t.x,t[4],#t)',
'table_call_last': 'local function f() return 2,3,4 end local t={1,f()} print(t[1],t[2],t[3],t[4],#t)',
'table_call_middle': 'local function f() return 2,3 end local t={1,f(),5} print(t[1],t[2],t[3],t[4],#t)',
'table_vararg': 'local function f(...) local t={0,...} print(t[1],t[2],t[3],t[4],#t) end f(2,nil,4)',
'table_only_call': 'local function f() return 2,3 end local t={f()} print(t[1],t[2],t[3],#t)',
'table_record_after_call': 'local function f() return 2,3 end local t={1,f(),x=9} print(t[1],t[2],t[3],t.x,#t)',
'table_general_order': 'local function k() print("key") return "x" end local function v() print("value") return 4 end local t={[k()]=v()} print(t.x)',
'numeric_negative': 'for i=5,1,-2 do print(i) end',
'numeric_zero_step': 'local n=0 for i=1,3,0 do n+=1 if n==3 then break end end print(n)',
'generic_pairs': 'local t={a=1,b=2} for k,v in pairs(t) do print(k,v) end',
'generic_multi': 'for k,v in next,{a=1,b=2} do print(k,v) end',
'logical': 'local function f() print("right") return 7 end print(false and f()) print(true or f()) print(nil or 4)',
'ifexpr': 'local x=if 1<2 then "yes" else "no" print(x)',
'compound_index': 'local t={1,2} local function k() print("key") return 1 end t[k()] += 4 print(t[1])',
'method_def': 'local t={x=2} function t:f(a) return self.x+a end print(t:f(3))',
'global_func': 'function foo(a) return a*2 end print(foo(4))',
'shadow': 'local x=1 do local x=2 print(x) end print(x)',
'while_break': 'local i=0 while true do i+=1 if i==3 then break end end print(i)',
'repeat_break': 'local i=0 repeat i+=1 if i==3 then break end until true print(i)',
'vararg_mid': 'local function f(...) return 1,...,3 end print(f(2,4))',
'call_args': 'local function f(a,b,c) print(a,b,c) end f((1+2),4,5)',
'const_attr': 'local x <const> = 1 print(x)',
'type_alias': 'type X = number local x: X = 1 print(x)',
'export_type': 'export type X = number local x: X = 1 print(x)',
}
results=[]
for name,source in cases.items():
    path='/tmp/luraph-work/audit_'+name+'.lua'
    open(path,'w').write(source+'\n')
    try:
        original=subprocess.run([LUAU,path],capture_output=True,text=True,timeout=10)
        program=compile_file(path,AST)
        obf=emit_program(program)
        opath='/tmp/luraph-work/audit_'+name+'_obf.lua'
        open(opath,'w').write(obf)
        produced=subprocess.run([LUAU,opath],capture_output=True,text=True,timeout=10)
        same=(original.returncode==produced.returncode and original.stdout==produced.stdout)
        status='PASS' if same and original.returncode==0 else 'FAIL'
        results.append((name,status,original,produced))
        print('\n=== %s %s ==='%(name,status))
        print('original rc=%d out=%r err=%r'%(original.returncode,original.stdout,original.stderr[-300:]))
        print('obfuscated rc=%d out=%r err=%r'%(produced.returncode,produced.stdout,produced.stderr[-500:]))
    except Exception as e:
        results.append((name,'ERROR',None,None))
        print('\n=== %s ERROR ==='%name)
        print(type(e).__name__+': '+str(e))
        traceback.print_exc(limit=2)
print('\nSUMMARY')
for name,status,_,_ in results: print('%-28s %s'%(name,status))

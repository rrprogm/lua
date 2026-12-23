import os,sys,subprocess,traceback
ROOT='/workspace/github__rrprogm__lua';sys.path.insert(0,ROOT)
from obfuscator.compiler import compile_file
from obfuscator.emitter_v2 import emit_program
LUAU='/tmp/luraph-work/luau-src/build/luau';AST='/tmp/luraph-work/luau-src/build/luau-ast'
cases={
'repeat_condition_local':'local x=0 repeat local y=2 x+=y until x+y>3 print(x,y)',
'repeat_condition_side_effect':'local x=0 local function cond() x+=1 print("cond",x) return x>=3 end repeat local y=4 x+=y until cond() print(x)',
'continue_nested':'for i=1,3 do for j=1,3 do if j==2 then continue end if i==2 then break end print(i,j) end end',
'continue_while_nested':'local i=0 while i<3 do i+=1 local j=0 while j<3 do j+=1 if j==2 then continue end print(i,j) end end',
'loop_capture_numeric':'local fs={} for i=1,3 do fs[i]=function() return i end end print(fs[1](),fs[2](),fs[3]())',
'loop_capture_generic':'local fs={} for k,v in ipairs({4,5,6}) do fs[k]=function() return v end end print(fs[1](),fs[2](),fs[3]())',
'loop_capture_repeat':'local fs={} local i=0 repeat i+=1 fs[i]=function() return i end until i==3 print(fs[1](),fs[2](),fs[3]())',
'call_nil_tail':'local function f() return nil,2,nil end local function p(...) print(...) end p(1,f()) p(f())',
'call_zero_tail':'local function f() return end local function p(...) print(select("#",...)) end p(1,f()) p(f())',
'call_vararg_tail':'local function p(...) print(...) end local function f(...) p(0,...) p(...) end f(nil,2,nil)',
'method_vararg':'local t={x=2} function t:f(a,...) print(self.x,a,...) end t:f(3,nil,4)',
'method_nested_tail':'local t={x=2} function t:f(a) return a,self.x end local function p(...) print(...) end p(t:f(3))',
'assign_varargs':'local function f(...) local a,b,c,d=f(...) print(a,b,c,d) end f(1,nil,3)',
'assign_call_nil':'local function f() return nil,2,nil end local a,b,c,d=f() print(a,b,c,d)',
'return_group_call':'local function f() return 1,2 end local function g() return (f()),3 end print(g())',
'return_assert_call':'local function f() return 1,2 end local function g() return (f()) :: number,3 end print(g())',
'ifexpr_call':'local function f() return 2 end print(if true then f() else f()+1)',
'logical_call_args':'local function f() return 2,3 end local function p(...) print(...) end p(true and f() or 4) p(false and f() or 4)',
'table_dynamic_key':'local function k() print("key") return "x" end local t={[k()]=4} print(t.x)',
'table_duplicate':'local t={x=1,x=2,[1]=3,[1]=4} print(t.x,t[1],#t)',
'table_dynamic_duplicate':'local function k() return "x" end local t={[k()]=1,x=2} print(t.x)',
'table_bool_key':'local t={[true]=4,[false]=5} print(t[true],t[false])',
'table_nil_key':'local ok,err=pcall(function() local t={[nil]=4} return t end) print(ok)',
'table_nested':'local t={1,{2,3},x={4,5}} print(t[1],t[2][1],t[2][2],t.x[1],t.x[2])',
'table_empty':'local t={} print(#t,next(t))',
'table_string_keys':'local t={["a\"b"]=1,["a]b"]=2} print(t["a\"b"],t["a]b"])',
'compound_table_side_effect':'local t={1} local function tab() print("tab") return t end local function key() print("key") return 1 end local function val() print("val") return 4 end tab()[key()] += val() print(t[1])',
'compound_global':'x=2 x+=3 print(x)',
'compound_captured':'local x=2 local function f() x+=3 end f() print(x)',
'shadow_capture':'local x=1 local function f() local x=2 return x end print(f(),x)',
'const_capture':'local x=math.abs(-2) local function f() return x end print(f())',
'long_string':'local x=[==[a\n b]==] print(x)',
'interp_escape':'local x=2 print(`a\\`b {x} c\\{d}`)',
'interp_object':'local t=setmetatable({}, {__tostring=function() return "TABLE" end}) print(`t={t}`)',
'interp_mutation':'tostring=function() return "CHANGED" end print(`value={1}`)',
}
results=[]
for name,source in cases.items():
 path='/tmp/luraph-work/more_'+name+'.lua';open(path,'w').write(source+'\n')
 try:
  original=subprocess.run([LUAU,path],capture_output=True,text=True,timeout=10)
  program=compile_file(path,AST);obf=emit_program(program)
  opath='/tmp/luraph-work/more_'+name+'_obf.lua';open(opath,'w').write(obf)
  produced=subprocess.run([LUAU,opath],capture_output=True,text=True,timeout=10)
  same=original.returncode==produced.returncode and original.stdout==produced.stdout
  status='PASS' if same and original.returncode==0 else 'FAIL'
  results.append((name,status))
  print('\n=== %s %s ==='%(name,status))
  print('original',original.returncode,repr(original.stdout),repr(original.stderr[-200:]))
  print('obfuscated',produced.returncode,repr(produced.stdout),repr(produced.stderr[-400:]))
 except Exception as e:
  results.append((name,'ERROR'));print('\n=== %s ERROR ==='%name);print(type(e).__name__,e);traceback.print_exc(limit=1)
print('\nSUMMARY')
for n,s in results:print('%-32s %s'%(n,s))

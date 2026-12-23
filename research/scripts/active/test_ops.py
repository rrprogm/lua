import sys
sys.path.insert(0,'.')
from obfuscator.emitter import HEADER, GLOBALS

def make(name, code, const, handlers, used):
 d='while true do local op=code[pc] '
 for i,op in enumerate(used):
  d+=('if ' if i==0 else 'elseif ')+'op==%d then %s '%(op,handlers[op])
 d+='end end'
 parts=[HEADER,'','return setmetatable({']
 for k,g in GLOBALS: parts.append('[%d]=%s,'%(k,g))
 # add math.abs and string.upper hardcoded entries
 parts += ['[20]=math.abs,','[21]=string.upper,']
 parts += ['Pp=function(K,P,U)','local code=P[P[1]]','local const=P[3]','local regs={}','local S,h','S,h=1,function(...)','local pc=1',d,'end','return h','end,','Oo=function(K)','local P={[1]=2,[2]={%s},[3]={%s}}'%(','.join(map(str,code)),','.join(lua_const(x) for x in const)),'local f=K:Pp(P,nil)','return f','end','},{ }):Oo()(...)']
 open('/tmp/luraph-work/'+name+'.lua','w').write('\n'.join(parts)+'\n')

def lua_const(x):
 if isinstance(x,str): return '"'+x.replace('\\','\\\\').replace('"','\\"')+'"'
 if x is True: return 'true'
 if x is False: return 'false'
 return str(x)

def ins(op,a=0,b=0,c=0): return [op,a,b,c]
H={
 1:'regs[code[pc+1]]=const[code[pc+2]];pc+=4',
 3:'regs[code[pc+1]]=regs[code[pc+2]]+regs[code[pc+3]];pc+=4',
 7:'regs[code[pc+1]]=-regs[code[pc+2]];pc+=4',
 11:'regs[code[pc+1]]=regs[code[pc+2]][regs[code[pc+3]]];pc+=4',
 12:'regs[code[pc+1]][regs[code[pc+2]]]=regs[code[pc+3]];pc+=4',
 13:'regs[code[pc+1]]={};pc+=4',
 14:'regs[code[pc+1]]=regs[code[pc+2]](unpack(regs,code[pc+1]+1,code[pc+1]+code[pc+3]));pc+=4',
 15:'return regs[code[pc+1]]',
 16:'regs[code[pc+1]]=math.abs(regs[code[pc+2]]);pc+=4',
 17:'regs[code[pc+1]]=string.upper(regs[code[pc+2]]);pc+=4',
}
# table: r1={}; r1["a"]=42; return r1.a
make('tableops',ins(13,1)+ins(1,2,1)+ins(1,3,2)+ins(12,1,3,2)+ins(11,1,1,3)+ins(15,1),[{},42,'a'],H,[13,1,12,11,15])
# direct global call: r1=math.abs(-3); return r1
make('globcall',ins(1,2,1)+ins(7,1,2)+ins(16,1,1)+ins(15,1),[-3],H,[1,7,16,15])
# generic call through register: r1=math.abs; r2=-3; r1=r1(r2); return r1
# Need GETGLOBAL opcode 18 direct
H[18]='regs[code[pc+1]]=math.abs;pc+=4'
make('regcall',ins(18,1)+ins(1,2,1)+ins(7,2,2)+ins(14,1,1,1)+ins(15,1),[-3],H,[18,1,7,14,15])

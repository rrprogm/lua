import sys
sys.path.insert(0,'.')
from obfuscator.emitter import HEADER, GLOBALS
# fixed 4-slot instructions; constants in separate pool
# 1: r1 = const[1] (6), 2: r2 = const[2] (7), 3: r1 = r1*r2, 4: return r1
H={
 1:'regs[code[pc+1]]=const[code[pc+2]];pc+=4',
 2:'regs[code[pc+1]]=regs[code[pc+2]];pc+=4',
 3:'regs[code[pc+1]]=regs[code[pc+2]]*regs[code[pc+3]];pc+=4',
 4:'return regs[code[pc+1]]',
 5:'pc=code[pc+1]',
 6:'if regs[code[pc+1]] then pc=code[pc+2] else pc+=4 end',
}
def ins(op,a=0,b=0,c=0): return [op,a,b,c]
code=ins(1,1,1)+ins(1,2,2)+ins(3,1,1,2)+ins(4,1)
const=[6,7]
d='while true do local op=code[pc] '
for i,op in enumerate([1,1,3,4]):
 d+=('if ' if i==0 else 'elseif ')+'op==%d then %s '%(op,H[op])
d+='end end'
parts=[HEADER,'','return setmetatable({']
for k,g in GLOBALS: parts.append('[%d]=%s,'%(k,g))
parts += ['Pp=function(K,P,U)','local code=P[P[1]]','local const=P[3]','local regs={}','local S,h','S,h=1,function(...)','local pc=1',d,'end','return h','end,','Oo=function(K)','local P={[1]=2,[2]={%s},[3]={%s}}'%(','.join(map(str,code)),','.join(map(str,const))),'local f=K:Pp(P,nil)','return f','end','},{ }):Oo()(...)']
open('/tmp/luraph-work/fixed.lua','w').write('\n'.join(parts)+'\n')

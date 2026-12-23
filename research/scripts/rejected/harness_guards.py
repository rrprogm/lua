from pathlib import Path
base=Path('/tmp/luraph-work/strong_norand.lua').read_text()
variants={'strong_norand':base}
variants['entry_pid_error']=base.replace('Oo=function(K)\n','Oo=function(K)\nif __PID then error("LPH_CRASH") end\n',1)
variants['entry_ent_error']=base.replace('Oo=function(K)\n','Oo=function(K)\nif __ENT then error("LPH_CRASH") end\n',1)
variants['entry_pa_error']=base.replace('Oo=function(K)\n','Oo=function(K)\nif __PA then error("LPH_CRASH") end\n',1)
variants['entry_pid_trap']=base.replace('Oo=function(K)\n','Oo=function(K)\nif __PID then K[3002](K)() end\n',1)
variants['program_pid_error']=base.replace('regs[1]=K[1000];regs[1]=nil\n','regs[1]=K[1000];regs[1]=nil\nif __PID then error("LPH_CRASH") end\n')
for name,text in variants.items():
    Path('/tmp/luraph-work/'+name+'.lua').write_text(text)
    print(name,len(text),text.count('LPH_CRASH'))

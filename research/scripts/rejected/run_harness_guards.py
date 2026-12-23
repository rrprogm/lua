from pathlib import Path
import os, subprocess, concurrent.futures, time
root=Path('/tmp/luraph-work'); larp=Path('/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator'); cao=Path('/workspace/github__caomod2077__Deobfuscator-Luraph-V15')
names=['strong_norand','entry_pid_error','entry_ent_error','entry_pa_error','entry_pid_trap','program_pid_error']
def run(item):
    name,tool=item; src=root/(name+'.lua'); out=root/(name+'_'+tool+'.lua'); log=root/(name+'_'+tool+'.log')
    if tool=='larp':
        cmd=['python3',str(larp/'Deobfuscator/deobf/deob.py'),str(src),'-o',str(out),'--obfuscator','luraph_v15']; cwd=larp/'Deobfuscator/deobf'; env=os.environ.copy(); env['DEVIRT_LOADERS']='1'; timeout=60
    else:
        cmd=['node',str(cao/'deob.js'),str(src),'-o',str(out),'--timeout','45']; cwd=cao; env=os.environ.copy(); timeout=60
    t=time.time()
    try:
        p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout); rc=p.returncode; text=(p.stdout or '')+(p.stderr or '')
    except subprocess.TimeoutExpired as e:
        rc=124; text=str(e.stdout or '')+str(e.stderr or '')+'\nTIMEOUT'
    log.write_text(text); recovered=out.read_text(errors='replace') if out.exists() else ''
    markers=[m for m in ('LPH_CRASH','devirt:','Unsupported:','WalkIncomplete','VMCrash','endless loop','TIMEOUT','devirtualization failed','script error') if m in text+recovered]
    return name,tool,rc,round(time.time()-t,1),out.stat().st_size if out.exists() else 0,markers,recovered[:100].replace('\n','\\n')
items=[(n,t) for n in names for t in ('larp','cao')]
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    for r in pool.map(run,items): print(r,flush=True)

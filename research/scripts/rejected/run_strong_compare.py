from pathlib import Path
import os, subprocess, concurrent.futures, time
root=Path('/tmp/luraph-work')
larp=Path('/workspace/github__larpcorrupt__luraph-v15-v14.x-deobfuscator')
cao=Path('/workspace/github__caomod2077__Deobfuscator-Luraph-V15')
src=root/'verify_123_strong.lua'

def run(tool):
    out=root/f'strong_{tool}.lua'; log=root/f'strong_{tool}.log'
    if tool=='larp':
        cmd=['python3',str(larp/'Deobfuscator/deobf/deob.py'),str(src),'-o',str(out),'--obfuscator','luraph_v15']
        cwd=larp/'Deobfuscator/deobf'; env=os.environ.copy(); env['DEVIRT_LOADERS']='1'; timeout=120
    else:
        cmd=['node',str(cao/'deob.js'),str(src),'-o',str(out),'--timeout','90']
        cwd=cao; env=os.environ.copy(); timeout=105
    started=time.time()
    try:
        p=subprocess.run(cmd,cwd=cwd,env=env,capture_output=True,text=True,timeout=timeout)
        rc=p.returncode; text=(p.stdout or '')+(p.stderr or '')
    except subprocess.TimeoutExpired as e:
        rc=124; text=str(e.stdout or '')+str(e.stderr or '')+'\nTIMEOUT'
    log.write_text(text)
    recovered=out.read_text(errors='replace') if out.exists() else ''
    markers=[m for m in ('LPH_CRASH','devirt:','Unsupported:','WalkIncomplete','VMCrash','endless loop','TIMEOUT','devirtualization failed') if m in text+recovered]
    return tool,rc,round(time.time()-started,1),out.stat().st_size if out.exists() else 0,markers,recovered[:160].replace('\n','\\n'),str(log)

with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    for result in pool.map(run,('larp','cao')): print(result,flush=True)

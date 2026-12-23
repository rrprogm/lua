from pathlib import Path
base=Path('/tmp/luraph-work/strength_base.lua').read_text()
guard='regs[1]=K[1000];regs[1]=nil\n'

def scoped(text, start_marker, end_marker):
    start=text.index(start_marker)
    end=text.index(end_marker,start) if end_marker else len(text)
    section=text[start:end]
    needle='local regs=table.create(32)\n'
    if needle not in section:
        raise ValueError((start_marker,'missing'))
    section=section.replace(needle,needle+guard,1)
    return text[:start]+section+text[end:]

variants={'base':base}
variants['actual_loader']=scoped(base,'[2001]=function','[2000]=function')
variants['actual_main']=scoped(base,'[2000]=function','[2002]=function')
variants['actual_compat']=scoped(base,'[2002]=function','Oo=function')
variants['actual_main_compat']=scoped(scoped(base,'[2000]=function','[2002]=function'),'[2002]=function','Oo=function')
variants['actual_all']=scoped(scoped(scoped(base,'[2001]=function','[2000]=function'),'[2000]=function','[2002]=function'),'[2002]=function','Oo=function')
for name,text in variants.items():
    Path('/tmp/luraph-work/scope_'+name+'.lua').write_text(text)
    print(name,len(text),text.count(guard))

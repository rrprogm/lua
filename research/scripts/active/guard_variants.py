from pathlib import Path
base = Path('/tmp/luraph-work/strength_base.lua').read_text()
variants = {
    'base': base,
    'proto_reg_2002': base.replace(
        '[2002]=function(K,P,U)\nlocal code=P[P[1]]',
        '[2002]=function(K,P,U)\nlocal code=P[P[1]]', 1),
    'proto_reg_all': base.replace(
        'local regs=table.create(32)\nlocal pc=1',
        'local regs=table.create(32)\nregs[1]=P;regs[1]=nil\nlocal pc=1'),
    'proto_reg_compat': base.replace(
        '[2002]=function(K,P,U)\nlocal code=P[P[1]]\nlocal const=P[3]\nlocal original_tostring=tostring\nlocal call_results={}\nlocal S,h\nS,h=1,function(...)\nlocal regs=table.create(32)\nlocal pc=1',
        '[2002]=function(K,P,U)\nlocal code=P[P[1]]\nlocal const=P[3]\nlocal original_tostring=tostring\nlocal call_results={}\nlocal S,h\nS,h=1,function(...)\nlocal regs=table.create(32)\nregs[1]=P;regs[1]=nil\nlocal pc=1'),
    'code_reg_all': base.replace(
        'local regs=table.create(32)\nlocal pc=1',
        'local regs=table.create(32)\nregs[1]=code;regs[1]=nil\nlocal pc=1'),
    'actual_proto_reg_all': base.replace(
        'local regs=table.create(32)\nlocal pc=1',
        'local regs=table.create(32)\nregs[1]=K[1000];regs[1]=nil\nlocal pc=1'),
    'proto_write_all': base.replace(
        'local regs=table.create(32)\nlocal pc=1',
        'local regs=table.create(32)\nP[1]=P[1]\nlocal pc=1'),
}
for name, text in variants.items():
    Path('/tmp/luraph-work/guard_' + name + '.lua').write_text(text)
    print(name, len(text), text.count('regs[1]=P'), text.count('regs[1]=code'), text.count('P[1]=P[1]'))

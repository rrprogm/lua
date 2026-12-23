"""Fixed-width register VM instruction set and Luau handler templates."""

HALT = 0
LOADK = 1
MOVE = 2
ADD = 3
SUB = 4
MUL = 5
DIV = 6
MOD = 7
POW = 8
NEG = 9
LEN = 10
NOT = 11
CONCAT = 12
GETTAB = 13
SETTAB = 14
NEWTAB = 15
CALL0 = 16
CALL1 = 17
CALL2 = 18
CALL3 = 19
CALLM = 20
RETURN0 = 21
RETURN1 = 22
RETURN = 23
JMP = 24
JMPIF = 25
JMPIFNOT = 26
LT = 27
LE = 28
EQ = 29
VARARG = 30
CLOSURE = 31
GETRET = 32
LOADNIL = 33
LOADTRUE = 34
LOADFALSE = 35
RETURNVARARG = 36
GETUP = 37
SETUP = 38
CALLROOT = 39
RETURNRESULTS = 40
CLOSUREX = 41
RETURNMIXED = 42
RETURNCALL = 43
CALLTAIL = 44
PACKVARARG = 45
TABLEAPPEND = 46
TOSTRING = 47
NEWTABX = 48
FLOORDIV = 49

OPERANDS = {
    HALT: 0,
    LOADK: 2,
    MOVE: 2,
    ADD: 3,
    SUB: 3,
    MUL: 3,
    DIV: 3,
    MOD: 3,
    POW: 3,
    FLOORDIV: 3,
    NEG: 2,
    LEN: 2,
    NOT: 2,
    CONCAT: 3,
    GETTAB: 3,
    SETTAB: 3,
    NEWTAB: 1,
    CALL0: 1,
    CALL1: 1,
    CALL2: 1,
    CALL3: 1,
    CALLM: 3,
    RETURN0: 0,
    RETURN1: 1,
    RETURN: 2,
    JMP: 1,
    JMPIF: 2,
    JMPIFNOT: 2,
    LT: 3,
    LE: 3,
    EQ: 3,
    VARARG: 2,
    CLOSURE: 3,
    GETRET: 2,
    LOADNIL: 1,
    LOADTRUE: 1,
    LOADFALSE: 1,
    RETURNVARARG: 1,
    GETUP: 3,
    SETUP: 3,
    CALLROOT: 0,
    RETURNRESULTS: 0,
    CLOSUREX: 3,
    RETURNMIXED: 3,
    RETURNCALL: 2,
    CALLTAIL: 2,
    PACKVARARG: 1,
    TABLEAPPEND: 2,
    TOSTRING: 2,
    NEWTABX: 2,
}


def _advance(body):
    return body + ";pc+=4"


HANDLERS = {
    HALT: "return",
    LOADK: _advance("regs[code[pc+1]]=const[code[pc+2]]"),
    MOVE: _advance("regs[code[pc+1]]=regs[code[pc+2]]"),
    ADD: _advance("regs[code[pc+1]]=regs[code[pc+2]]+regs[code[pc+3]]"),
    SUB: _advance("regs[code[pc+1]]=regs[code[pc+2]]-regs[code[pc+3]]"),
    MUL: _advance("regs[code[pc+1]]=regs[code[pc+2]]*regs[code[pc+3]]"),
    DIV: _advance("regs[code[pc+1]]=regs[code[pc+2]]/regs[code[pc+3]]"),
    MOD: _advance("regs[code[pc+1]]=regs[code[pc+2]]%regs[code[pc+3]]"),
    POW: _advance("regs[code[pc+1]]=regs[code[pc+2]]^regs[code[pc+3]]"),
    FLOORDIV: _advance("regs[code[pc+1]]=regs[code[pc+2]]//regs[code[pc+3]]"),
    NEG: _advance("regs[code[pc+1]]=-regs[code[pc+2]]"),
    LEN: _advance("regs[code[pc+1]]=#regs[code[pc+2]]"),
    NOT: _advance("regs[code[pc+1]]=not regs[code[pc+2]]"),
    CONCAT: _advance("regs[code[pc+1]]=regs[code[pc+2]]..regs[code[pc+3]]"),
    GETTAB: _advance("regs[code[pc+1]]=regs[code[pc+2]][regs[code[pc+3]]]"),
    SETTAB: _advance("regs[code[pc+2]][regs[code[pc+3]]]=regs[code[pc+1]]"),
    NEWTAB: _advance("regs[code[pc+1]]={}"),
    CALL0: _advance("regs[code[pc+1]]=regs[code[pc+1]]()"),
    CALL1: _advance("regs[code[pc+1]]=regs[code[pc+1]](regs[code[pc+1]+1])"),
    CALL2: _advance("regs[code[pc+1]]=regs[code[pc+1]](regs[code[pc+1]+1],regs[code[pc+1]+2])"),
    CALL3: _advance("regs[code[pc+1]]=regs[code[pc+1]](regs[code[pc+1]+1],regs[code[pc+1]+2],regs[code[pc+1]+3])"),
    CALLM: _advance("local r=table.pack(regs[code[pc+2]](unpack(regs,code[pc+2]+1,code[pc+2]+code[pc+3])));call_results=r;regs[code[pc+1]]=r[1]"),
    RETURN0: "return",
    RETURN1: "return regs[code[pc+1]]",
    RETURN: "return unpack(regs,code[pc+1],code[pc+1]+code[pc+2]-1)",
    JMP: "pc=code[pc+1]",
    JMPIF: "if regs[code[pc+1]] then pc=code[pc+2] else pc+=4 end",
    JMPIFNOT: "if not regs[code[pc+1]] then pc=code[pc+2] else pc+=4 end",
    LT: _advance("regs[code[pc+1]]=regs[code[pc+2]]<regs[code[pc+3]]"),
    LE: _advance("regs[code[pc+1]]=regs[code[pc+2]]<=regs[code[pc+3]]"),
    EQ: _advance("regs[code[pc+1]]=regs[code[pc+2]]==regs[code[pc+3]]"),
    VARARG: _advance("regs[code[pc+1]]=select(code[pc+2],...)"),
    CLOSURE: _advance("regs[code[pc+1]]=fns[code[pc+2]]"),
    CLOSUREX: _advance("regs[code[pc+1]]=K[code[pc+2]][9](K,K[code[pc+2]],{})"),
    CALLTAIL: _advance("call_results=table.pack(regs[code[pc+1]](unpack(call_results,1,call_results.n)));regs[code[pc+1]]=call_results[1]"),
    PACKVARARG: _advance("call_results=table.pack(select(code[pc+1],...))"),
    TABLEAPPEND: _advance("local t=regs[code[pc+1]];local i=code[pc+2];table.move(call_results,1,call_results.n,i,t)"),
    TOSTRING: _advance("regs[code[pc+1]]=original_tostring(regs[code[pc+2]])"),
    NEWTABX: _advance("regs[code[pc+1]]=K[5000+code[pc+2]]()"),
    GETRET: _advance("regs[code[pc+1]]=call_results[code[pc+2]]"),
    GETUP: _advance("regs[code[pc+1]]=U[code[pc+2]][7][U[code[pc+2]][6]]"),
    SETUP: _advance("U[code[pc+2]][7][U[code[pc+2]][6]]=regs[code[pc+1]]"),
    LOADNIL: _advance("regs[code[pc+1]]=nil"),
    LOADTRUE: _advance("regs[code[pc+1]]=true"),
    LOADFALSE: _advance("regs[code[pc+1]]=false"),
    CALLROOT: "local r=table.pack(K[4000](...));return unpack(r,1,r.n)",
    RETURNRESULTS: "return unpack(call_results,1,call_results.n)",
    RETURNVARARG: "return select(code[pc+1],...)",
}


def lua_string(value):
    out = ['"']
    for byte in value.encode("utf-8"):
        if byte == 34:
            out.append('\\"')
        elif byte == 92:
            out.append("\\\\")
        elif 32 <= byte <= 126:
            out.append(chr(byte))
        else:
            out.append("\\%03d" % byte)
    out.append('"')
    return "".join(out)


def handlers_for(program):
    handlers = dict(HANDLERS)
    for name, (read_op, write_op) in program.global_ops.items():
        key = lua_string(name)
        handlers[read_op] = _advance("regs[code[pc+1]]=getfenv()[%s]" % key)
        handlers[write_op] = _advance("getfenv()[%s]=regs[code[pc+1]]" % key)
    return handlers


def _valid_global(name):
    if not name or not (name[0].isalpha() or name[0] == "_"):
        return False
    return all(c.isalnum() or c == "_" for c in name)


def used_opcodes(proto):
    return sorted({ins.op for ins in proto.instructions})


def render_dispatch(proto, program, handler_overrides=None, balanced=False, junk=False):
    used = used_opcodes(proto)
    handlers = handlers_for(program)
    if handler_overrides:
        handlers.update(handler_overrides)
    for op in used:
        if op not in handlers:
            raise ValueError("no handler for opcode %d" % op)
    return_ops = {HALT, RETURN0, RETURN1, RETURN, RETURNVARARG, CALLROOT, RETURNRESULTS, RETURNMIXED, RETURNCALL}
    ordered = [op for op in used if op not in return_ops] + [op for op in used if op in return_ops]
    if balanced:
        def build(items):
            if len(items) == 1:
                op = items[0]
                return "if op==%d then %s end" % (op, handlers[op])
            middle = len(items) // 2
            left, right = items[:middle], items[middle:]
            return "if op<=%d then %s else %s end" % (max(left), build(left), build(right))
        tree = build(sorted(used))
    else:
        parts = []
        for index, op in enumerate(ordered):
            handler = handlers[op]
            if op in return_ops:
                handler = "do %s end" % handler
            kw = "if" if index == 0 else "elseif"
            parts.append("%s op==%d then %s" % (kw, op, handler))
        tree = " ".join(parts)
    lines = ["while true do", "local op=code[pc]", tree]
    if junk:
        lines.append("if op==998 and (1+1==3) then error(\"junk\") end")
    if balanced:
        lines.append("end")
    else:
        lines.extend(["end", "end"])
    return " ".join(lines)

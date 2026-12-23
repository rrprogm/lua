"""Luraph v15.2-shaped Luau emitter (clean-room).

Emits a single-file obfuscated chunk with the structural patterns the public
deobfuscators key on (see docs/v15-architecture.md):

  * v15 header comment
  * ``return setmetatable({...}, {}):entry()(...)`` envelope
  * numeric-keyed hardcoded globals (``[n] = bit32.x / buffer.y / ...``)
  * a closure maker ``function(K, P, U)`` whose proto parameter P is
    self-indexed (``P[P[1]]``), building the VM closure through the
    ``S, h = n, function(...) ... end`` assignment pattern
  * a vararg VM closure containing a bare dispatch loop
    ``while true do local op = code[pc]; if-tree ... end``

The VM is a small register machine. Instructions live in a flat integer array
``code`` inside the proto table; each opcode has a fixed operand count and a
generic handler that reads its operands from ``code[pc+k]``.
"""

# Opcodes -------------------------------------------------------------------

OP_HALT = 0        # return regs[1]
OP_LOADK = 1       # regs[a] = k            operands: a, k
OP_MOVE = 2        # regs[a] = regs[b]      operands: a, b
OP_ADD = 3         # regs[a] = regs[b] + regs[c]
OP_SUB = 4         # regs[a] = regs[b] - regs[c]
OP_MUL = 5         # regs[a] = regs[b] * regs[c]
OP_DIV = 6         # regs[a] = regs[b] / regs[c]
OP_NEG = 7         # regs[a] = -regs[b]
OP_LEN = 8         # regs[a] = #regs[b]
OP_NOT = 9         # regs[a] = not regs[b]
OP_CONCAT = 10     # regs[a] = regs[b] .. regs[c]
OP_GETTAB = 11     # regs[a] = regs[b][regs[c]]
OP_SETTAB = 12     # regs[b][regs[c]] = regs[a]
OP_NEWTAB = 13     # regs[a] = {}
OP_CALL = 14       # regs[a] = regs[b](regs[a+1 .. a+nargs])
OP_RETURN = 15     # return regs[a]

OPERANDS = {
    OP_HALT: 0,
    OP_LOADK: 2,
    OP_MOVE: 2,
    OP_ADD: 3,
    OP_SUB: 3,
    OP_MUL: 3,
    OP_DIV: 3,
    OP_NEG: 2,
    OP_LEN: 2,
    OP_NOT: 2,
    OP_CONCAT: 3,
    OP_GETTAB: 3,
    OP_SETTAB: 3,
    OP_NEWTAB: 1,
    OP_CALL: 3,
    OP_RETURN: 1,
}

# Generic handler bodies: operands are read from code[pc+k]; pc advances by
# 1 + operand count. Dispatched on the opcode local, mirroring Luraph's
# if-tree shape so vmmap.resolve() can map opcodes to handler blocks.

_HANDLERS = {
    OP_HALT: "return regs[1]",
    OP_LOADK: "regs[code[pc+1]]=code[pc+2];pc+=3",
    OP_MOVE: "regs[code[pc+1]]=regs[code[pc+2]];pc+=3",
    OP_ADD: "regs[code[pc+1]]=regs[code[pc+2]]+regs[code[pc+3]];pc+=4",
    OP_SUB: "regs[code[pc+1]]=regs[code[pc+2]]-regs[code[pc+3]];pc+=4",
    OP_MUL: "regs[code[pc+1]]=regs[code[pc+2]]*regs[code[pc+3]];pc+=4",
    OP_DIV: "regs[code[pc+1]]=regs[code[pc+2]]/regs[code[pc+3]];pc+=4",
    OP_NEG: "regs[code[pc+1]]=-regs[code[pc+2]];pc+=3",
    OP_LEN: "regs[code[pc+1]]=#regs[code[pc+2]];pc+=3",
    OP_NOT: "regs[code[pc+1]]=not regs[code[pc+2]];pc+=3",
    OP_CONCAT: "regs[code[pc+1]]=regs[code[pc+2]]..regs[code[pc+3]];pc+=4",
    OP_GETTAB: "regs[code[pc+1]]=regs[code[pc+2]][regs[code[pc+3]]];pc+=4",
    OP_SETTAB: "regs[code[pc+2]][regs[code[pc+3]]]=regs[code[pc+1]];pc+=4",
    OP_NEWTAB: "regs[code[pc+1]]={};pc+=2",
    OP_CALL: "regs[code[pc+1]]=regs[code[pc+2]](unpack(regs,code[pc+1]+1,code[pc+1]+code[pc+3]));pc+=4",
    OP_RETURN: "return regs[code[pc+1]]",
}


class Asm:
    """Tiny assembler: builds the flat instruction array."""

    def __init__(self):
        self.code = []

    def emit(self, op, *operands):
        assert len(operands) == OPERANDS[op], (op, operands)
        self.code.append(op)
        self.code.extend(operands)

    def halt(self):
        self.emit(OP_HALT)

    def loadk(self, a, k):
        self.emit(OP_LOADK, a, k)

    def move(self, a, b):
        self.emit(OP_MOVE, a, b)

    def binop(self, op, a, b, c):
        self.emit(op, a, b, c)

    def return_reg(self, a):
        self.emit(OP_RETURN, a)

    def bytes(self):
        return list(self.code)


def used_opcodes(code):
    ops = set()
    i = 0
    while i < len(code):
        op = code[i]
        ops.add(op)
        i += 1 + OPERANDS[op]
    return ops


def render_dispatch(code):
    """Render the dispatch loop: one elseif branch per used opcode."""
    lines = ["while true do", "local op=code[pc]"]
    first = True
    for op in sorted(used_opcodes(code)):
        kw = "if" if first else "elseif"
        lines.append("%s op==%d then %s" % (kw, op, _HANDLERS[op]))
        first = False
    lines.append("end")
    lines.append("end")
    return " ".join(lines)


HEADER = "-- This file was protected using Luraph Obfuscator v15.2 [https://lura.ph/]"

GLOBALS = [
    (1, "bit32.bxor"),
    (2, "buffer.readu8"),
    (3, "buffer.writeu8"),
    (4, "string.char"),
    (5, "table.insert"),
    (6, "math.floor"),
    (7, "type"),
    (8, "pcall"),
    (9, "setmetatable"),
    (10, "unpack"),
]


def emit(code, entry_name="Oo", maker_name="Pp"):
    """Emit the full obfuscated chunk for bytecode ``code`` (list of ints)."""
    # Self-indexed proto: P[P[1]] = P[2] = instruction array.
    proto_lua = "{[1]=2,[2]={%s}}" % ",".join(str(b) for b in code)
    dispatch = render_dispatch(code)
    parts = [HEADER, "", "return setmetatable({"]
    for k, g in GLOBALS:
        parts.append("[%d]=%s," % (k, g))
    parts.append("%s=function(K,P,U)" % maker_name)
    parts.append("local code=P[P[1]]")
    parts.append("local regs={}")
    parts.append("local S,h")
    parts.append("S,h=1,function(...)")
    parts.append("local pc=1")
    parts.append(dispatch)
    parts.append("end")
    parts.append("return h")
    parts.append("end,")
    parts.append("%s=function(K)" % entry_name)
    parts.append("local P=%s" % proto_lua)
    parts.append("local f=K:%s(P,nil)" % maker_name)
    parts.append("return f")
    parts.append("end")
    parts.append("},{ }):%s()(...)" % entry_name)
    return "\n".join(parts) + "\n"


def obfuscate(code, **kw):
    return emit(code, **kw)

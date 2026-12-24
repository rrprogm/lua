"""Recovered mode-0 Luraph parallel-array instruction codec."""

from . import ir
from . import numeric_vm
from . import vm

MODE = 0
OP_LOAD_GLOBAL = 0
OP_RETURN = 2
OP_CALL_CONSTANT = 3
OP_PACK_VARARG = 4
OP_DECODE_PACK = 5
OP_DECODE_BUFFER = 6
OP_NOP = 7
MASK = 0xFFFFFFFF
BUFFER_NOP_OPERANDS = (97, 223, 254)


def _u32(value):
    return value & MASK


def _bxor(left, right):
    return _u32(left) ^ _u32(right)


def encode_instruction(instruction, self_decode=True):
    if instruction.op == OP_PACK_VARARG and self_decode:
        if not 0 <= instruction.b <= 127:
            raise ValueError("reference vararg destination must fit in seven bits")
        encoded_x = ((_bxor(instruction.op, 43) << 7) | _bxor(instruction.b, 121)) & MASK
        return ir.Instruction(
            OP_DECODE_PACK,
            _bxor(instruction.a, 39),
            encoded_x,
            _bxor(instruction.c, 102),
        )
    if instruction.op in (
        OP_LOAD_GLOBAL,
        OP_RETURN,
        OP_CALL_CONSTANT,
        OP_PACK_VARARG,
        OP_DECODE_PACK,
        OP_DECODE_BUFFER,
        OP_NOP,
    ):
        return instruction
    raise ValueError("unsupported reference opcode %d" % instruction.op)


def decode_instruction(opcode, b, x, h):
    if opcode == OP_DECODE_PACK:
        return ir.Instruction(
            _bxor(x >> 7, 43),
            _bxor(b, 39),
            _bxor(x & 127, 121),
            _bxor(h, 102),
        )
    if opcode == OP_DECODE_BUFFER:
        return ir.Instruction(OP_NOP, *BUFFER_NOP_OPERANDS)
    if opcode in (OP_LOAD_GLOBAL, OP_RETURN, OP_CALL_CONSTANT, OP_PACK_VARARG, OP_NOP):
        return ir.Instruction(opcode, b, x, h)
    raise ValueError("unsupported encoded reference opcode %d" % opcode)


def lower_program(program):
    if len(program.protos) != 1 or program.protos[0] is None:
        raise ValueError("reference lowering supports one straight-line prototype")
    proto = program.protos[0]
    instructions = proto.instructions
    if len(instructions) != 9:
        raise ValueError("reference lowering supports one global constant call")
    for index, (register, value) in enumerate(((1, 1), (2, 6), (3, 7))):
        ins = instructions[index]
        if ins.op != vm.LOADK or ins.a != register or proto.constants[ins.b - 1] != value:
            raise ValueError("reference lowering found an unsupported prologue")
    read, move, load, call, result_move, result = instructions[3:]
    global_names = {read_op: name for name, (read_op, _) in program.global_ops.items()}
    if read.op not in global_names or move.op != vm.MOVE or load.op != vm.LOADK:
        raise ValueError("reference lowering found an unsupported call sequence")
    if call.op != vm.CALL1 or result_move.op != vm.MOVE or result.op != vm.RETURN:
        raise ValueError("reference lowering found an unsupported return sequence")
    if move.a != call.a or move.b != read.a or load.a != call.a + 1:
        raise ValueError("reference lowering found inconsistent registers")
    if result_move.b != call.a or result.b != 0:
        raise ValueError("reference lowering found unsupported return values")
    argument = proto.constants[load.b - 1]
    if not isinstance(argument, str):
        raise ValueError("reference lowering requires a string argument")
    lowered = ir.Proto(
        instructions=[
            ir.Instruction(OP_PACK_VARARG, 1, 36, 0),
            ir.Instruction(OP_DECODE_BUFFER, 110, 5, 0),
            ir.Instruction(OP_LOAD_GLOBAL, 1, 5, 0),
            ir.Instruction(OP_CALL_CONSTANT, 1, 0, 4),
            ir.Instruction(OP_RETURN),
        ],
        constants=[None, None, global_names[read.op], argument],
        params=proto.params,
        vararg=True,
        depth=proto.depth,
        reg_count=37,
    )
    return ir.Program(
        protos=[lowered],
        root=0,
        table_shapes=program.table_shapes,
    )


def ensure_reference_program(program):
    try:
        for proto in program.protos:
            if proto is not None:
                for instruction in proto.instructions:
                    encode_instruction(instruction, self_decode=False)
        return program
    except ValueError:
        return lower_program(program)


def encode_proto(proto, self_decode=True):
    arrays = {"L": [], "K": [], "q": [], "o": []}
    for instruction in proto.instructions:
        encoded = encode_instruction(instruction, self_decode=self_decode)
        arrays["L"].append(encoded.a)
        arrays["K"].append(encoded.b)
        arrays["q"].append(encoded.op)
        arrays["o"].append(encoded.c)
    proto.numeric = {
        "format": "reference",
        "mode": MODE,
        "entry": 1,
        **arrays,
    }
    return proto


def encode_program(program, self_decode=True):
    for proto in program.protos:
        if proto is not None:
            encode_proto(proto, self_decode=self_decode)
    return program


def instructions_from_numeric(proto):
    image = proto.numeric
    length = len(image["q"])
    instructions = []
    for index in range(length):
        instructions.append(
            decode_instruction(
                image["q"][index],
                image["L"][index],
                image["K"][index],
                image["o"][index],
            )
        )
    return instructions


def proto_lua(proto):
    return numeric_vm.proto_lua(proto)


def render_dispatch(proto=None, program=None):
    return '''local VB=P[10] or {}
local VX=P[11] or {}
local VM=P[2] or {}
local Vh=P[13] or {}
local const=P[3] or {}
local regs=table.create(P[7] or 32)
local pc=P[15] or 1
while true do
local op=VM[pc]
if op==0 then
regs[VB[pc]]=getfenv()[const[pc]]
elseif op==2 then
return
elseif op==3 then
regs[VB[pc]](const[pc])
elseif op==4 then
local count=VB[pc]
local dest=VX[pc]
table.move({...},1,count-1,dest,regs)
regs[dest+count-1]=table.pack(select(count,...))
elseif op==5 then
local packed=VX[pc]
VB[pc]=bit32.bxor(VB[pc],39)%4294967296
Vh[pc]=bit32.bxor(Vh[pc],102)%4294967296
VX[pc]=bit32.bxor(bit32.band(packed,127),121)%4294967296
VM[pc]=bit32.bxor(bit32.rshift(packed,7),43)%4294967296
pc-=1
elseif op==6 then
VB[pc]=97
VX[pc]=223
Vh[pc]=254
VM[pc]=7
pc-=1
elseif op~=7 then
error("unsupported reference opcode")
end
pc+=1
end'''

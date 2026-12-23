"""Emitter for programs compiled to the fixed-width register VM."""
import copy

from . import crypto
from . import ir
from . import obfuscation
from . import payload as payload_codec
from . import protections
from . import vm
from .emitter import HEADER, GLOBALS

MAX_CAPTURE_DEPTH = 16
LOADER_GLOBALS = [
    (11, "table.create"),
    (12, "table.pack"),
    (13, "table.unpack"),
    (14, "select"),
    (15, "string.byte"),
    (16, "string.sub"),
    (17, "table.concat"),
    (18, "tonumber"),
    (19, "error"),
    (20, "next"),
]


def lua_value(value):
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return vm.lua_string(value)
    raise ValueError("unsupported constant %r" % (value,))


def proto_key(index):
    return 1000 + index


def maker_key(index=0):
    return 2000


def materialize_proto(program, index):
    original = program.protos[index]
    instructions = []
    for ins in original.instructions:
        if ins.op == vm.CLOSURE:
            child = ins.b - 1
            instructions.append(ir.Instruction(ins.op, ins.a, proto_key(child), maker_key()))
        else:
            instructions.append(ir.Instruction(ins.op, ins.a, ins.b, ins.c))
    return ir.Proto(
        instructions=instructions,
        constants=original.constants,
        params=original.params,
        vararg=original.vararg,
        name=original.name,
        depth=original.depth,
        reg_count=original.reg_count,
        captures=original.captures,
    )


def proto_lua(proto):
    code = ir.instruction_stream(proto)
    constants = ",".join(lua_value(value) for value in proto.constants)
    return "{[1]=2,[2]={%s},[3]={%s}}" % (",".join(str(value) for value in code), constants)


def closure_handler():
    ancestors = "".join(",U[%d]" % depth for depth in range(1, MAX_CAPTURE_DEPTH + 1))
    body = "regs[code[pc+1]]=K[code[pc+3]](K,K[code[pc+2]],{{regs}%s})" % ancestors
    return body + ";pc+=4"


def root_upvalues():
    return "{%s}" % ",".join("{{}}" for _ in range(MAX_CAPTURE_DEPTH))


def frame_prologue():
    return "local frames={%s}" % ",".join(
        "[%d]=U[%d][1]" % (depth, depth) for depth in range(1, MAX_CAPTURE_DEPTH + 1)
    )


def loader_proto():
    return ir.Proto(
        instructions=[ir.Instruction(vm.CALLROOT), ir.Instruction(vm.RETURN, 1, 0)],
        reg_count=32,
    )


def loader_call_handler(program):
    return "local f=K[%d](K,K[%d],%s);local r=table.pack(f(...));return unpack(r,1,r.n)" % (
        maker_key(), proto_key(program.root), root_upvalues()
    )


def loader_maker_parts(program):
    dispatch = vm.render_dispatch(
        loader_proto(), program, handler_overrides={vm.CALLROOT: loader_call_handler(program)}
    )
    return [
        "[1500]=%s," % proto_lua(loader_proto()),
        "[2001]=function(K,P,U)",
        "local code=P[P[1]]",
        "local const=P[3]",
        "local call_results={}",
        "local S,h",
        "S,h=1,function(...)",
        "local regs=table.create(32)",
        "local pc=1",
        dispatch,
        "end",
        "return h",
        "end,",
    ]


def emit_program(program, entry_name="Oo", maker_name="Pp", encrypt=True, seed=0x4C50, self_modifying=True, lazy_strings=True, anti_tamper=True, balanced=True, junk=True, randomize=True):
    if self_modifying:
        program = protections.apply_self_modifying(program)
    materialized = [materialize_proto(program, index) for index in range(len(program.protos))]
    payload_program = copy.deepcopy(program)
    for index, proto in enumerate(materialized):
        payload_program.protos[index].instructions = proto.instructions
    combined = ir.Proto(instructions=[ins for proto in materialized for ins in proto.instructions])
    dispatch = vm.render_dispatch(
        combined,
        program,
        balanced=balanced,
        junk=junk,
        handler_overrides={
            vm.CLOSURE: closure_handler(),
            vm.GETUP: "regs[code[pc+1]]=frames[code[pc+2]][code[pc+3]];pc+=4",
            vm.SETUP: "frames[code[pc+2]][code[pc+3]]=regs[code[pc+1]];pc+=4",
            **protections.handler_overrides(self_modifying),
        },
    )
    parts = [HEADER, "", "return setmetatable({"]
    for key, value in GLOBALS + LOADER_GLOBALS:
        parts.append("[%d]=%s," % (key, value))
    integrity = encrypt and anti_tamper
    if encrypt:
        encrypted = crypto.encrypt_payload(payload_program, seed, lazy_strings=lazy_strings)
        parts.append("Payload=%s," % crypto.lua_payload(encrypted))
        if integrity:
            parts.append("Checksum=%d," % crypto.payload_checksum(encrypted))
            parts.append("[3002]=%s," % payload_codec.trap_factory())
            parts.append("[3003]=%s," % payload_codec.verifier_function())
        parts.append("[3000]=%s," % payload_codec.decoder_function())
        if lazy_strings:
            parts.append("[3001]=%s," % payload_codec.lazy_index_function())
    else:
        for index, proto in enumerate(materialized):
            parts.append("[%d]=%s," % (proto_key(index), proto_lua(proto)))
    parts.extend(loader_maker_parts(program))
    parts.extend([
        "[%d]=function(K,P,U)" % maker_key(),
        "local code=P[P[1]]",
        "local const=P[3]",
        frame_prologue(),
        "local call_results={}",
        "local S,h",
        "S,h=1,function(...)",
        "local regs=table.create(%d)" % max(32, max(proto.reg_count for proto in materialized)),
        "local pc=1",
        dispatch,
        "end",
        "return h",
        "end,",
        "%s=function(K)" % entry_name,
    ])
    if encrypt:
        parts.append(payload_codec.decoder_entry(anti_tamper=integrity))
    parts.extend([
        "local loader=K[2001](K,K[1500],nil)",
        "return loader",
        "end",
        "},{ }):%s()(...)" % entry_name,
    ])
    source = "\n".join(parts) + "\n"
    if randomize:
        source = obfuscation.randomize_identifiers(
            source,
            seed ^ 0x9E3779B9,
            preserve=set(program.global_ops),
        )
    return source

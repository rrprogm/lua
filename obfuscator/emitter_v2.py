"""Emitter for programs compiled to the fixed-width register VM."""
import copy
import re

from . import crypto
from . import ir
from . import obfuscation
from . import numeric_vm
from . import reference_vm
from . import outer as outer_codec
from . import payload as payload_codec
from . import protections
from . import runtime as runtime_codec
from . import vm
from .emitter import GLOBALS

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

OUTER_DECODER_KEY = 3004
REFERENCE_MAKER_KEY = 2003


def version_header(version):
    if not isinstance(version, str) or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)*", version):
        raise ValueError("invalid Luraph version label")
    return "-- This file was protected using Luraph Obfuscator v%s [https://lura.ph/]" % version


def lua_value(value):
    if value is None:
        return "nil"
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
        if ins.op in (vm.CLOSURE, vm.CLOSUREX):
            child = ins.b - 1
            operand = maker_key() if ins.op == vm.CLOSURE else ins.c
            instructions.append(ir.Instruction(ins.op, ins.a, proto_key(child), operand))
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


def closure_handler(program):
    branches = []
    for site_id in sorted(program.closure_sites):
        site = program.closure_sites[site_id]
        parent = site["parent"]
        captures = []
        for depth, parent_reg in site["captures"]:
            if depth == 1:
                if isinstance(parent_reg, ir.BoxRef):
                    captures.append("regs[%d]" % parent_reg.reg)
                else:
                    captures.append("{[7]=regs,[6]=%d}" % parent_reg)
            else:
                slot = parent.capture_slots.get((depth - 1, parent_reg))
                if slot is None:
                    raise ValueError("missing pass-through capture %r" % ((depth - 1, parent_reg),))
                captures.append("U[%d]" % slot)
        branches.append(
            "code[pc+3]==%d then regs[code[pc+1]]=K[code[pc+2]][9](K,K[code[pc+2]],{%s})"
            % (site_id, ",".join(captures))
        )
    fallback = "regs[code[pc+1]]=K[code[pc+2]][9](K,K[code[pc+2]],{})"
    if not branches:
        return fallback + ";pc+=4"
    return "if " + " elseif ".join(branches) + " else " + fallback + " end;pc+=4"


def root_upvalues():
    return "{}"


def table_shape_factory(shape_id, items):
    fields = []
    clears = []
    array_index = 0
    for item_index, item in enumerate(items):
        kind = item.get("kind")
        if kind == "item":
            array_index += 1
            fields.append("false")
            clears.append("t[%d]=nil;" % array_index)
            continue
        if kind not in ("record", "general"):
            raise ValueError("unsupported table item %s" % kind)
        key = item["key"]
        key_type = key.get("type")
        value = key.get("value")
        constant = key_type in (
            "AstExprConstantNumber",
            "AstExprConstantString",
            "AstExprConstantBoolean",
            "AstExprConstantBool",
        ) and value is not None
        if constant and isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
            constant = False
        if constant:
            encoded = lua_value(value)
        else:
            encoded = vm.lua_string("__luraph_shape_%d_%d" % (shape_id, item_index))
        fields.append("[%s]=false" % encoded)
        clears.append("t[%s]=nil;" % encoded)
    body = "local t={%s}" % ",".join(fields)
    body += "".join(clears)
    return "function()%s return t end" % body


def dynamic_call_handler(program):
    counts = sorted({
        ins.b
        for proto in program.protos
        if proto is not None
        for ins in proto.instructions
        if ins.op == vm.CALLTAIL
    })
    if not counts:
        counts = [0]
    branches = []
    for count in counts:
        fixed = ["regs[code[pc+1]+%d]" % (index + 1) for index in range(count)]
        args = fixed + ["unpack(call_results,1,call_results.n)"]
        action = "call_results=table.pack(regs[code[pc+1]](%s));regs[code[pc+1]]=call_results[1]" % ",".join(args)
        branches.append("code[pc+2]==%d then %s" % (count, action))
    fallback = "call_results=table.pack(regs[code[pc+1]](unpack(call_results,1,call_results.n)));regs[code[pc+1]]=call_results[1]"
    return "if " + " elseif ".join(branches) + " else " + fallback + " end;pc+=4"


def mixed_return_handler(program, call=False):
    opcode = vm.RETURNCALL if call else vm.RETURNMIXED
    counts = sorted({
        ins.b
        for proto in program.protos
        if proto is not None
        for ins in proto.instructions
        if ins.op == opcode
    })
    if not counts:
        counts = [0]
    branches = []
    for count in counts:
        if call:
            tail = "unpack(call_results,1,call_results.n)"
        else:
            tail = "select(code[pc+3],...)"
        if count == 0:
            action = "return " + tail
        else:
            fixed = ["regs[code[pc+1]+%d]" % index for index in range(count)]
            action = "local r=table.pack(%s);return unpack(r,1,r.n)" % ",".join(fixed + [tail])
        branches.append("code[pc+2]==%d then %s" % (count, action))
    return "if " + " elseif ".join(branches) + " else return end"


def loader_proto():
    return ir.Proto(
        instructions=[ir.Instruction(vm.CALLROOT), ir.Instruction(vm.RETURN, 1, 0)],
        reg_count=32,
    )


def loader_call_handler(program):
    return "local f=K[%d][9](K,K[%d],%s);local r=table.pack(f(...));return unpack(r,1,r.n)" % (
        proto_key(program.root), proto_key(program.root), root_upvalues()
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
        "local original_tostring=tostring",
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


def program_register_prologue(reg_count, anti_devirt=False):
    prologue = "local regs=table.create(%d)" % reg_count
    if anti_devirt:
        prologue += "\nregs[1]=K[1000];regs[1]=nil"
    return prologue


def runtime_proto_lua(proto):
    code = ir.instruction_stream(proto)
    constants = ",".join(lua_value(value) for value in proto.constants)
    return "{[1]=2,[2]={%s},[3]={%s},[4]=%d,[5]=%d,[6]=%d,[7]=%d}" % (
        ",".join(str(value) for value in code),
        constants,
        proto.params,
        1 if proto.vararg else 0,
        proto.depth,
        proto.reg_count,
    )


def self_host_loader_parts(program, luau_ast, balanced, junk, luraph_outer=False, outer_subtract=outer_codec.DEFAULT_SUBTRACT, outer_digit_order=outer_codec.DEFAULT_DIGIT_ORDER, outer_with_substitutions=False):
    compiled = runtime_codec.compile_runtime(
        luau_ast,
        include_outer=luraph_outer,
        outer_subtract=outer_subtract,
        outer_digit_order=outer_digit_order,
        outer_with_substitutions=outer_with_substitutions,
    )
    runtime_program, bootstrap, lazy = compiled[:3]
    root_loader = runtime_codec.root_loader_proto()
    protos = [bootstrap, root_loader, lazy]
    keys = [
        runtime_codec.BOOTSTRAP_KEY,
        runtime_codec.ROOT_LOADER_KEY,
        runtime_codec.LAZY_KEY,
    ]
    if luraph_outer:
        protos.append(compiled[3])
        keys.append(runtime_codec.OUTER_KEY)
    loader_program = ir.Program(
        protos=protos,
        global_ops=runtime_program.global_ops,
        table_shapes=runtime_program.table_shapes,
    )
    combined = runtime_codec.combined_proto(protos)
    dispatch = vm.render_dispatch(
        combined,
        loader_program,
        handler_overrides={
            vm.CALLROOT: loader_call_handler(program),
            vm.NEWTABX: "regs[code[pc+1]]=K[%d+code[pc+2]]();pc+=4" % runtime_codec.SHAPE_BASE,
        },
        balanced=balanced,
        junk=junk,
    )
    parts = []
    for shape_id, items in enumerate(runtime_program.table_shapes):
        parts.append(
            "[%d]=%s," % (runtime_codec.SHAPE_BASE + shape_id, table_shape_factory(shape_id, items))
        )
    for key, proto in zip(keys, protos):
        parts.append("[%d]=%s," % (key, runtime_proto_lua(proto)))
    parts.extend([
        "[2001]=function(K,P,U)",
        "local code=P[P[1]]",
        "local const=P[3]",
        "local original_tostring=tostring",
        "local call_results={}",
        "local S,h",
        "S,h=1,function(...)",
        "local regs=table.create(P[7] or 32)",
        "local pc=1",
        dispatch,
        "end",
        "return h",
        "end,",
    ])
    return parts


def self_host_entry(outer=False):
    lines = [
        "K[1500][9]=K[2001]",
        "K[1501][9]=K[2001]",
        "K[1502][9]=K[2001]",
        "local decode=K[2001](K,K[1500],nil)",
    ]
    payload = "K.Payload"
    if outer:
        lines.extend([
            "K[%d][9]=K[2001]" % runtime_codec.OUTER_KEY,
            "local outer_decode=K[2001](K,K[%d],nil)" % runtime_codec.OUTER_KEY,
            "local payload=outer_decode(K,K.Payload)",
        ])
        payload = "payload"
    lines.extend([
        "local decoded=decode(K,%s)" % payload,
        "for i=1,#decoded do",
        "local proto=decoded[i]",
        "if proto[14]==0 then proto[9]=K[2003] elseif proto[14] then proto[9]=K[2002] elseif K.__MK0 then proto[9]=K.__MK0 else proto[9]=K[2002] end",
        "K[999+i]=proto",
        "end",
        "local loader=K[2001](K,K[1501],nil)",
        "return loader",
    ])
    return lines


def emit_program(program, entry_name="Oo", maker_name="Pp", encrypt=True, seed=0x4C50, self_modifying=True, lazy_strings=True, anti_tamper=True, balanced=True, junk=True, randomize=True, anti_devirt=False, self_host=True, luau_ast=None, luraph_outer=True, outer_subtract=outer_codec.DEFAULT_SUBTRACT, outer_digit_order=outer_codec.DEFAULT_DIGIT_ORDER, numeric_vm_enabled=False, reference_vm_enabled=False, outer_substitutions=None, header_version="15.2"):
    if self_host and not encrypt:
        raise ValueError("self_host requires an encrypted payload")
    if luraph_outer and not encrypt:
        raise ValueError("luraph_outer requires an encrypted payload")
    if numeric_vm_enabled and reference_vm_enabled:
        raise ValueError("numeric and reference VM backends are mutually exclusive")
    if outer_substitutions is not None and not (encrypt and luraph_outer):
        raise ValueError("outer substitutions require encrypted Luraph outer framing")
    if reference_vm_enabled:
        program = reference_vm.ensure_reference_program(program)
    if self_modifying and not reference_vm_enabled:
        program = protections.apply_self_modifying(program)
    materialized = [materialize_proto(program, index) for index in range(len(program.protos))]
    if reference_vm_enabled:
        for proto in materialized:
            reference_vm.encode_proto(proto)
    elif numeric_vm_enabled:
        for proto in materialized:
            numeric_vm.encode_proto(proto)
    payload_program = copy.deepcopy(program)
    for index, proto in enumerate(materialized):
        payload_program.protos[index].instructions = proto.instructions
        if numeric_vm_enabled or reference_vm_enabled:
            payload_program.protos[index].numeric = copy.deepcopy(proto.numeric)
    combined = ir.Proto(instructions=[ins for proto in materialized for ins in proto.instructions])
    handler_overrides = {
        vm.CLOSUREX: closure_handler(program),
        vm.CALLTAIL: dynamic_call_handler(program),
        vm.GETUP: "regs[code[pc+1]]=U[code[pc+2]][7][U[code[pc+2]][6]];pc+=4",
        vm.SETUP: "U[code[pc+2]][7][U[code[pc+2]][6]]=regs[code[pc+1]];pc+=4",
        vm.RETURNMIXED: mixed_return_handler(program),
        vm.RETURNCALL: mixed_return_handler(program, call=True),
        **protections.handler_overrides(self_modifying),
    }
    dispatch = vm.render_dispatch(
        combined,
        program,
        balanced=balanced,
        junk=junk,
        handler_overrides=handler_overrides,
    )
    numeric_dispatch = None
    if numeric_vm_enabled:
        numeric_dispatch = numeric_vm.render_dispatch(
            combined,
            program,
            balanced=balanced,
            junk=junk,
            handler_overrides=handler_overrides,
        )
    parts = [version_header(header_version), "", "return setmetatable({"]
    for key, value in GLOBALS + LOADER_GLOBALS:
        parts.append("[%d]=%s," % (key, value))
    for shape_id, items in enumerate(program.table_shapes):
        parts.append("[%d]=%s," % (5000 + shape_id, table_shape_factory(shape_id, items)))
    integrity = encrypt and anti_tamper
    if encrypt:
        encrypted = crypto.encrypt_payload(payload_program, seed, lazy_strings=lazy_strings)
        if luraph_outer:
            wrapped = outer_codec.wrap_payload(
                encrypted,
                outer_subtract,
                outer_digit_order,
                substitutions=outer_substitutions,
            )
            parts.append("Payload=%s," % outer_codec.lua_long_string(wrapped))
            parts.append("PayloadLength=%d," % len(encrypted))
            if outer_substitutions is not None:
                parts.append("OuterSubstitutions=%s," % outer_codec.lua_substitution_table(outer_substitutions))
            if not self_host:
                parts.append(
                    "[%d]=%s,"
                    % (
                        OUTER_DECODER_KEY,
                        outer_codec.decoder_function(
                            outer_subtract,
                            outer_digit_order,
                            with_substitutions=outer_substitutions is not None,
                        ),
                    )
                )
        else:
            parts.append("Payload=%s," % crypto.lua_payload(encrypted))
        if integrity:
            parts.append("Checksum=%d," % crypto.payload_checksum(encrypted))
            if not self_host:
                parts.append("[3002]=%s," % payload_codec.trap_factory())
                parts.append("[3003]=%s," % payload_codec.verifier_function())
        if not self_host:
            parts.append("[3000]=%s," % payload_codec.decoder_function())
            if lazy_strings:
                parts.append("[3001]=%s," % payload_codec.lazy_index_function())
    else:
        for index, proto in enumerate(materialized):
            if reference_vm_enabled:
                encoded = reference_vm.proto_lua(proto)
            elif numeric_vm_enabled:
                encoded = numeric_vm.proto_lua(proto)
            else:
                encoded = proto_lua(proto)
            parts.append("[%d]=%s," % (proto_key(index), encoded))
    if self_host:
        parts.extend(
            self_host_loader_parts(
                program,
                luau_ast,
                balanced,
                junk,
                luraph_outer,
                outer_subtract,
                outer_digit_order,
                outer_substitutions is not None,
            )
        )
    else:
        parts.extend(loader_maker_parts(program))
    if reference_vm_enabled:
        compatibility_maker = [
            "[%d]=function(K,P,U)" % REFERENCE_MAKER_KEY,
            "local S,h",
            "S,h=1,function(...)",
            reference_vm.render_dispatch(),
            "end",
            "return h",
            "end,",
        ]
    elif numeric_vm_enabled:
        compatibility_maker = [
            "[%d]=function(K,P,U)" % (maker_key() + 2),
            "local VL=P[10] or {}",
            "local VK=P[11] or {}",
            "local VQ=P[2]",
            "local VO=P[13] or {}",
            "local const=P[3]",
            "local original_tostring=tostring",
            "local call_results={}",
            "local S,h",
            "S,h=1,function(...)",
            program_register_prologue(max(32, max(proto.reg_count for proto in materialized)), anti_devirt),
            "local pc=P[15] or 1",
            numeric_dispatch,
            "end",
            "return h",
            "end,",
        ]
    else:
        compatibility_maker = [
            "[%d]=function(K,P,U)" % (maker_key() + 2),
            "local code=P[P[1]]",
            "local const=P[3]",
            "local original_tostring=tostring",
            "local call_results={}",
            "local S,h",
            "S,h=1,function(...)",
            program_register_prologue(max(32, max(proto.reg_count for proto in materialized)), anti_devirt),
            "local pc=1",
            dispatch,
            "end",
            "return h",
            "end,",
        ]
    parts.extend([
        "[%d]=function(K,A,B,C,D,E,F,G)" % maker_key(),
        "local P={A,B,C,D,E,F,G}",
        "local code=P[P[1]]",
        "local const=P[3]",
        "local original_tostring=tostring",
        "return function(U)",
        "local call_results={}",
        "return function(...)",
        program_register_prologue(max(32, max(proto.reg_count for proto in materialized)), anti_devirt),
        "local pc=1",
        dispatch,
        "end",
        "end",
        "end,",
    ] + compatibility_maker + [
        "%s=function(K)" % entry_name,
    ])
    if self_host:
        parts.extend(self_host_entry(luraph_outer))
        parts.extend([
            "end",
            "},{ }):%s()(...)" % entry_name,
        ])
    else:
        if encrypt:
            parts.append(payload_codec.decoder_entry(anti_tamper=integrity, outer=luraph_outer))
        else:
            parts.append("for i=0,%d do local proto=K[1000+i];if proto[14]==0 then proto[9]=K[2003] elseif proto[14] then proto[9]=K[2002] elseif K.__MK0 then proto[9]=K.__MK0 else proto[9]=K[2002] end end" % (len(materialized) - 1))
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

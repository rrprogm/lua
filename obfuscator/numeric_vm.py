"""Numeric parallel-array instruction images and dispatch rendering."""
import re

from . import ir
from . import vm

MODE = 209
ARRAY_NAMES = ("L", "K", "q", "o")
NUMERIC_CODE_TAG = 0x7FFFFFFF


def _numeric_pc(value):
    if value <= 0 or (value - 1) % 4:
        raise ValueError("invalid fixed-width jump target %r" % (value,))
    return (value - 1) // 4 + 1


def encode_proto(proto):
    arrays = {name: [] for name in ARRAY_NAMES}
    for ins in proto.instructions:
        a, b, c = ins.a, ins.b, ins.c
        if ins.op == vm.JMP:
            a = _numeric_pc(a)
        elif ins.op in (vm.JMPIF, vm.JMPIFNOT):
            b = _numeric_pc(b)
        values = {"L": a, "K": b, "q": ins.op, "o": c}
        for name in ARRAY_NAMES:
            value = values[name]
            if not isinstance(value, int):
                raise ValueError("numeric VM operands must be integers")
            arrays[name].append(value)
    proto.numeric = {
        "mode": MODE,
        "entry": 1,
        **arrays,
    }
    return proto


def encode_program(program):
    for proto in program.protos:
        if proto is not None:
            encode_proto(proto)
    return program


def instructions_from_numeric(proto):
    image = proto.numeric
    length = len(image["q"])
    instructions = []
    for index in range(length):
        a = image["L"][index]
        b = image["K"][index]
        op = image["q"][index]
        c = image["o"][index]
        if op == vm.JMP:
            a = 1 + (a - 1) * 4
        elif op in (vm.JMPIF, vm.JMPIFNOT):
            b = 1 + (b - 1) * 4
        instructions.append(ir.Instruction(op, a, b, c))
    return instructions


def _replace_operand(match):
    offset = int(match.group(1))
    return ("VL", "VK", "VO")[offset - 1] + "[pc]"


def render_numeric_source(source):
    source = re.sub(r"code\[\s*pc\s*\+\s*([123])\s*\]", _replace_operand, source)
    source = re.sub(r"code\[\s*pc\s*\]", "VQ[pc]", source)
    source = re.sub(r"pc\s*\+=\s*4\b", "pc+=1", source)
    if "code[" in source:
        raise ValueError("unconverted fixed-width operand in numeric dispatch")
    return source


def render_dispatch(proto, program, handler_overrides=None, balanced=False, junk=False):
    source = vm.render_dispatch(
        proto,
        program,
        handler_overrides=handler_overrides,
        balanced=balanced,
        junk=junk,
    )
    return render_numeric_source(source)


def _lua_value(value):
    if value is None:
        return "nil"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return repr(value)
    if isinstance(value, str):
        return vm.lua_string(value)
    raise ValueError("unsupported constant %r" % (value,))


def _array_lua(values):
    return "{%s}" % ",".join(str(value) for value in values)


def proto_lua(proto):
    image = proto.numeric
    constants = ",".join(_lua_value(value) for value in proto.constants)
    return (
        "{[1]=2,[2]=%s,[3]={%s},[4]=%d,[5]=%d,[6]=%d,[7]=%d,"
        "[10]=%s,[11]=%s,[13]=%s,[14]=%d,[15]=%d}"
        % (
            _array_lua(image["q"]),
            constants,
            proto.params,
            1 if proto.vararg else 0,
            proto.depth,
            proto.reg_count,
            _array_lua(image["L"]),
            _array_lua(image["K"]),
            _array_lua(image["o"]),
            image["mode"],
            image["entry"],
        )
    )

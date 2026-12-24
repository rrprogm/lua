"""Intermediate representation for the register VM."""
from dataclasses import dataclass, field


@dataclass
class Instruction:
    op: int
    a: int = 0
    b: int = 0
    c: int = 0

    def values(self):
        return [self.op, self.a, self.b, self.c]


class BoxRef:
    def __init__(self, reg):
        self.reg = reg

    def __hash__(self):
        return hash((BoxRef, self.reg))

    def __eq__(self, other):
        return isinstance(other, BoxRef) and self.reg == other.reg

    def __repr__(self):
        return "BoxRef(%d)" % self.reg


@dataclass
class Proto:
    instructions: list = field(default_factory=list)
    constants: list = field(default_factory=list)
    params: int = 0
    vararg: bool = False
    name: str = "main"
    depth: int = 0
    reg_count: int = 32
    captures: list = field(default_factory=list)
    capture_slots: dict = field(default_factory=dict)
    numeric: dict = field(default_factory=dict)


@dataclass
class Program:
    protos: list = field(default_factory=list)
    root: int = 0
    global_ops: dict = field(default_factory=dict)
    closure_sites: dict = field(default_factory=dict)
    table_shapes: list = field(default_factory=list)

    def global_op(self, name, write=False):
        if name not in self.global_ops:
            index = len(self.global_ops)
            self.global_ops[name] = [100 + index * 2, 101 + index * 2]
        return self.global_ops[name][1 if write else 0]

    def add_const(self, proto, value):
        for i, old in enumerate(proto.constants):
            if type(old) is type(value) and old == value:
                return i + 1
        proto.constants.append(value)
        return len(proto.constants)


def instruction_stream(proto):
    return [value for ins in proto.instructions for value in ins.values()]

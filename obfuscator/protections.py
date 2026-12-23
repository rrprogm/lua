"""Optional instruction-level protection transforms."""
import copy

from . import vm

ENC_BASE = 1000000


def self_modifying_loadk_handler():
    return (
        "local v=code[pc+2] "
        "if v>=%d then code[pc+2]=v-%d else "
        "regs[code[pc+1]]=const[code[pc+2]];pc+=4 end" % (ENC_BASE, ENC_BASE)
    )


def apply_self_modifying(program):
    transformed = copy.deepcopy(program)
    for proto in transformed.protos:
        for ins in proto.instructions:
            if ins.op == vm.LOADK:
                ins.b += ENC_BASE
    return transformed


def handler_overrides(self_modifying=False):
    if not self_modifying:
        return {}
    return {vm.LOADK: self_modifying_loadk_handler()}

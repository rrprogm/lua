import os
import unittest

from obfuscator import ir, vm
from obfuscator.compiler import compile_ast
from obfuscator.emitter_v2 import emit_program
from obfuscator.frontend import parse_text


LUAU_AST = os.environ.get("LUAU_AST")


class DispatchTests(unittest.TestCase):
    def test_linear_return_handler_is_scoped(self):
        proto = ir.Proto(instructions=[ir.Instruction(vm.RETURN, 1, 1)])
        program = ir.Program(protos=[proto])
        source = vm.render_dispatch(proto, program, balanced=False, junk=True)
        self.assertIn("do return", source)
        self.assertLess(source.index("do return"), source.index("op==998"))


@unittest.skipUnless(LUAU_AST and os.path.isfile(LUAU_AST), "LUAU_AST is not set")
class CompilerTests(unittest.TestCase):
    def compile(self, source):
        return compile_ast(parse_text(source, LUAU_AST))

    def test_dynamic_capture_uses_box_slots(self):
        program = self.compile(
            "local x=math.abs(-40) local function add(y) return x+y end print(add(2))"
        )
        self.assertTrue(any(ins.op == vm.CLOSUREX for proto in program.protos for ins in proto.instructions))
        self.assertTrue(any(ins.op == vm.GETUP for proto in program.protos for ins in proto.instructions))
        self.assertTrue(all(ins.c == 0 for proto in program.protos for ins in proto.instructions if ins.op in (vm.GETUP, vm.SETUP)))

    def test_recursive_local_capture_is_emitted(self):
        program = self.compile(
            "local function fact(n) if n<=1 then return 1 end return n*fact(n-1) end print(fact(5))"
        )
        self.assertTrue(any(ins.op == vm.CLOSUREX for proto in program.protos for ins in proto.instructions))
        self.assertTrue(any(ins.op == vm.SETUP or ins.op == vm.GETUP for proto in program.protos for ins in proto.instructions))

    def test_mixed_return_opcodes(self):
        program = self.compile(
            "local function f() return 2,3 end local function h() return 1,f() end "
            "local function g(...) return 0,f(),... end local a,b,c,d,e=g(7,8) print(a,b,c,d,e,h())"
        )
        ops = {ins.op for proto in program.protos for ins in proto.instructions}
        self.assertIn(vm.RETURNMIXED, ops)
        self.assertIn(vm.RETURNCALL, ops)

    def test_two_level_and_compatibility_makers_are_emitted(self):
        program = self.compile("local x=1 local function f() return x end print(f())")
        source = emit_program(
            program,
            encrypt=False,
            self_modifying=False,
            lazy_strings=False,
            anti_tamper=False,
            randomize=False,
        )
        self.assertIn("return function(U)", source)
        self.assertIn("[2002]=function(K,P,U)", source)
        self.assertIn("K.__MK0", source)


if __name__ == "__main__":
    unittest.main()

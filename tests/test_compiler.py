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
            luraph_outer=False,
            self_modifying=False,
            lazy_strings=False,
            anti_tamper=False,
            randomize=False,
            self_host=False,
        )
        self.assertIn("return function(U)", source)
        self.assertIn("[2002]=function(K,P,U)", source)
        self.assertIn("K.__MK0", source)
        self.assertNotIn("regs[1]=K[1000];regs[1]=nil", source)
        self.assertNotIn("if __PID then error(\"LPH_CRASH\") end", source)

    def test_anti_devirt_prologue_is_limited_to_program_makers(self):
        program = self.compile("local x=1 print(x)")
        source = emit_program(
            program,
            encrypt=False,
            luraph_outer=False,
            self_modifying=False,
            lazy_strings=False,
            anti_tamper=False,
            randomize=False,
            anti_devirt=True,
            self_host=False,
        )
        guard = "regs[1]=K[1000];regs[1]=nil"
        self.assertEqual(source.count(guard), 2)
        self.assertNotIn("__PID", source)
        self.assertNotIn("LPH_CRASH", source)
        loader = source.split("[2001]=function", 1)[1].split("[2000]=function", 1)[0]
        self.assertNotIn(guard, loader)

    def test_expression_nodes(self):
        program = self.compile(
            "local x=2 print(`x={x}`) print((1+2) :: number)"
        )
        ops = {ins.op for proto in program.protos for ins in proto.instructions}
        self.assertIn(vm.TOSTRING, ops)

    def test_dynamic_value_opcodes(self):
        program = self.compile(
            "local function f(...) local t={...} print(f()) end f(1,2)"
        )
        ops = {ins.op for proto in program.protos for ins in proto.instructions}
        self.assertIn(vm.CALLTAIL, ops)
        self.assertIn(vm.PACKVARARG, ops)
        self.assertIn(vm.TABLEAPPEND, ops)
        self.assertIn(vm.NEWTABX, ops)

    def test_loop_bindings_use_boxes(self):
        program = self.compile(
            "local fs={} for i=1,3 do local y=i fs[i]=function() return y end end "
            "for k,v in ipairs({4,5}) do fs[k]=function() return v end end"
        )
        captures = [capture for proto in program.protos for capture in proto.captures]
        self.assertTrue(any(isinstance(value, ir.BoxRef) for _, value in captures))

    def test_type_only_and_floor_division(self):
        program = self.compile(
            "type X=number declare function external(x:number):string "
            "local x:X=7 print(x//2)"
        )
        self.assertEqual(len(program.protos), 1)
        self.assertIn(vm.FLOORDIV, {ins.op for ins in program.protos[0].instructions})

    def test_elseif_chain_is_compiled(self):
        program = self.compile(
            "local tag=2 if tag==0 then print('zero') elseif tag==2 then print('two') "
            "elseif tag==3 then print('three') else print('other') end"
        )
        constants = [value for proto in program.protos for value in proto.constants]
        for expected in ("zero", "two", "three", "other"):
            self.assertIn(expected, constants)

    def test_box_keys_are_initialized_at_function_entry(self):
        program = self.compile(
            "local K={} if K.Checksum then for i=1,2 do local x=i print(x) end end "
            "for i=1,2 do local y=i print(y) end"
        )
        root = program.protos[program.root]
        loaded = {
            root.constants[ins.b - 1]
            for ins in root.instructions
            if ins.op == vm.LOADK
        }
        self.assertTrue({1, 6, 7}.issubset(loaded))

    def test_self_host_removes_plaintext_decoder(self):
        program = self.compile("print('hello')")
        source = emit_program(program, self_host=True, luau_ast=LUAU_AST, randomize=False)
        self.assertNotIn("state=(state*257+101)", source)
        self.assertNotIn("hash=(hash*33", source)
        self.assertNotIn("function(K,s)", source)
        self.assertIn("[1500]=", source)
        self.assertIn("[1503]=", source)
        self.assertIn("outer_decode", source)
        self.assertNotIn("[3004]=function", source)
        self.assertIn("Payload=", source)


if __name__ == "__main__":
    unittest.main()

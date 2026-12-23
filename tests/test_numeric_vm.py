import unittest

from obfuscator import ir, numeric_vm, vm
from obfuscator.emitter_v2 import emit_program


class NumericVMTests(unittest.TestCase):
    def test_parallel_array_encoding_and_jump_targets(self):
        proto = ir.Proto(
            instructions=[
                ir.Instruction(vm.LOADK, 1, 1),
                ir.Instruction(vm.JMPIF, 1, 9),
                ir.Instruction(vm.ADD, 2, 1, 1),
                ir.Instruction(vm.RETURN, 1, 1),
            ],
            constants=[42],
        )
        numeric_vm.encode_proto(proto)
        image = proto.numeric
        self.assertEqual(image["q"], [vm.LOADK, vm.JMPIF, vm.ADD, vm.RETURN])
        self.assertEqual(image["L"][:2], [1, 1])
        self.assertEqual(image["K"][:2], [1, 3])
        self.assertEqual(numeric_vm.instructions_from_numeric(proto), proto.instructions)

    def test_numeric_dispatch_uses_array_operands_and_single_slot_pc(self):
        proto = ir.Proto(
            instructions=[
                ir.Instruction(vm.LOADK, 1, 1),
                ir.Instruction(vm.ADD, 2, 1, 1),
                ir.Instruction(vm.RETURN, 1, 1),
            ],
            constants=[42],
        )
        program = ir.Program(protos=[proto], root=0)
        source = numeric_vm.render_dispatch(proto, program)
        self.assertIn("local op=VQ[pc]", source)
        self.assertIn("regs[VL[pc]]=const[VK[pc]]", source)
        self.assertIn("pc+=1", source)
        self.assertNotIn("code[", source)
        self.assertNotIn("pc+=4", source)

    def test_emitter_uses_numeric_maker_and_proto(self):
        proto = ir.Proto(
            instructions=[
                ir.Instruction(vm.LOADK, 1, 1),
                ir.Instruction(vm.RETURN, 1, 1),
            ],
            constants=["hello"],
        )
        program = ir.Program(protos=[proto], root=0)
        source = emit_program(
            program,
            encrypt=False,
            self_host=False,
            self_modifying=False,
            lazy_strings=False,
            anti_tamper=False,
            randomize=False,
            luraph_outer=False,
            numeric_vm_enabled=True,
        )
        self.assertIn("local VL=P[10] or {}", source)
        self.assertIn("local op=VQ[pc]", source)
        self.assertIn("[14]=209", source)

    def test_numeric_proto_table_contains_all_arrays(self):
        proto = ir.Proto(
            instructions=[ir.Instruction(vm.RETURN, 1, 1)],
            constants=["hello"],
        )
        numeric_vm.encode_proto(proto)
        source = numeric_vm.proto_lua(proto)
        for field in ("[2]=", "[10]=", "[11]=", "[13]=", "[14]=209", "[15]=1"):
            self.assertIn(field, source)
        self.assertIn('"hello"', source)


if __name__ == "__main__":
    unittest.main()

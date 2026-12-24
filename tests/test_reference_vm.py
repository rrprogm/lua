import unittest

from obfuscator import crypto, ir, reference_vm, vm
from obfuscator.emitter_v2 import emit_program


class ReferenceVMTests(unittest.TestCase):
    def hello_proto(self):
        return ir.Proto(
            instructions=[
                ir.Instruction(reference_vm.OP_PACK_VARARG, 1, 36, 0),
                ir.Instruction(reference_vm.OP_DECODE_BUFFER, 110, 5, 0),
                ir.Instruction(reference_vm.OP_LOAD_GLOBAL, 1, 5, 0),
                ir.Instruction(reference_vm.OP_CALL_CONSTANT, 1, 0, 4),
                ir.Instruction(reference_vm.OP_RETURN),
            ],
            constants=[None, None, "print", "hello"],
            reg_count=37,
        )

    def test_pack_vararg_inverse_self_decode(self):
        original = ir.Instruction(reference_vm.OP_PACK_VARARG, 1, 36, 0)
        encoded = reference_vm.encode_instruction(original)
        self.assertEqual((encoded.op, encoded.a, encoded.b, encoded.c), (5, 38, 6109, 102))
        decoded = reference_vm.decode_instruction(encoded.op, encoded.a, encoded.b, encoded.c)
        self.assertEqual(decoded, original)

    def test_hello_reference_arrays_and_recovered_operations(self):
        proto = reference_vm.encode_proto(self.hello_proto())
        image = proto.numeric
        self.assertEqual(image["mode"], 0)
        self.assertEqual(image["L"], [38, 110, 1, 1, 0])
        self.assertEqual(image["K"], [6109, 5, 5, 0, 0])
        self.assertEqual(image["q"], [5, 6, 0, 3, 2])
        self.assertEqual(image["o"], [102, 0, 0, 4, 0])
        decoded = reference_vm.instructions_from_numeric(proto)
        self.assertEqual([ins.op for ins in decoded], [4, 7, 0, 3, 2])
        self.assertEqual((decoded[0].a, decoded[0].b, decoded[0].c), (1, 36, 0))
        self.assertEqual((decoded[1].a, decoded[1].b, decoded[1].c), (97, 223, 254))

    def test_lowers_compiler_global_constant_call(self):
        fixed = ir.Proto(
            instructions=[
                ir.Instruction(vm.LOADK, 1, 1),
                ir.Instruction(vm.LOADK, 2, 2),
                ir.Instruction(vm.LOADK, 3, 3),
                ir.Instruction(100, 7),
                ir.Instruction(vm.MOVE, 5, 7),
                ir.Instruction(vm.LOADK, 6, 4),
                ir.Instruction(vm.CALL1, 5),
                ir.Instruction(vm.MOVE, 4, 5),
                ir.Instruction(vm.RETURN, 1, 0),
            ],
            constants=[1, 6, 7, "hello"],
            reg_count=16,
        )
        program = ir.Program(protos=[fixed], root=0, global_ops={"print": [100, 101]})
        lowered = reference_vm.ensure_reference_program(program)
        reference_vm.encode_program(lowered)
        image = lowered.protos[0].numeric
        self.assertEqual(image["q"], [5, 6, 0, 3, 2])
        self.assertEqual(image["L"], [38, 110, 1, 1, 0])
        self.assertEqual(lowered.protos[0].constants, [None, None, "print", "hello"])

    def test_reference_payload_round_trip(self):
        proto = reference_vm.encode_proto(self.hello_proto())
        program = ir.Program(protos=[proto], root=0)
        payload = crypto.encrypt_payload(program, lazy_strings=False)
        decoded = crypto.decode_payload(payload)
        self.assertEqual(decoded[0]["numeric"]["mode"], 0)
        self.assertEqual(decoded[0]["numeric"]["q"], [5, 6, 0, 3, 2])
        self.assertEqual(decoded[0]["constants"], [None, None, "print", "hello"])

    def test_reference_dispatch_contains_self_decode_handlers(self):
        source = reference_vm.render_dispatch()
        self.assertIn("local op=VM[pc]", source)
        self.assertIn("bit32.rshift(packed,7)", source)
        self.assertIn("VM[pc]=7", source)
        self.assertIn("pc+=1", source)

    def test_emitter_uses_reference_maker_and_arrays(self):
        program = ir.Program(protos=[self.hello_proto()], root=0)
        source = emit_program(
            program,
            encrypt=False,
            self_host=False,
            self_modifying=False,
            lazy_strings=False,
            anti_tamper=False,
            randomize=False,
            luraph_outer=False,
            reference_vm_enabled=True,
        )
        self.assertIn("[2003]=function(K,P,U)", source)
        self.assertIn("local op=VM[pc]", source)
        self.assertIn("[2]={5,6,0,3,2}", source)
        self.assertIn("[10]={38,110,1,1,0}", source)
        self.assertIn("proto[14]==0 then proto[9]=K[2003]", source)


if __name__ == "__main__":
    unittest.main()

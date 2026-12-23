import unittest

from obfuscator import crypto, ir, numeric_vm, obfuscation, protections, vm


class CryptoTests(unittest.TestCase):
    def program(self):
        proto = ir.Proto(
            instructions=[
                ir.Instruction(vm.LOADK, 1, 1),
                ir.Instruction(vm.RETURN, 1, 1),
            ],
            constants=["hello", 42],
            reg_count=32,
        )
        return ir.Program(protos=[proto], root=0)

    def test_payload_round_trip_with_lazy_strings(self):
        program = self.program()
        payload = crypto.encrypt_payload(program, lazy_strings=True)
        self.assertTrue(payload.startswith(b"LPH:"))
        decoded = crypto.decode_payload(payload)
        self.assertEqual(decoded[0]["constants"], ["hello", 42.0])
        self.assertEqual(decoded[0]["code"], [vm.LOADK, 1, 1, 0, vm.RETURN, 1, 1, 0])

    def test_numeric_payload_round_trip(self):
        program = self.program()
        numeric_vm.encode_program(program)
        payload = crypto.encrypt_payload(program, lazy_strings=True)
        decoded = crypto.decode_payload(payload)
        self.assertEqual(decoded[0]["numeric"]["mode"], numeric_vm.MODE)
        self.assertEqual(decoded[0]["numeric"]["q"], [vm.LOADK, vm.RETURN])
        self.assertEqual(decoded[0]["constants"], ["hello", 42.0])

    def test_checksum_detects_payload_change(self):
        payload = crypto.encrypt_payload(self.program())
        changed = payload[:-1] + bytes([payload[-1] ^ 1])
        self.assertNotEqual(crypto.payload_checksum(payload), crypto.payload_checksum(changed))

    def test_self_modifying_operand(self):
        transformed = protections.apply_self_modifying(self.program())
        self.assertEqual(transformed.protos[0].instructions[0].b, 1 + protections.ENC_BASE)
        self.assertIn("code[pc+2]=v-%d" % protections.ENC_BASE, protections.self_modifying_loadk_handler())

    def test_identifier_randomization_skips_strings(self):
        source = "local code=1 -- code\nreturn 'code' .. code\n"
        changed = obfuscation.randomize_identifiers(source, 7)
        self.assertIn("'code'", changed)
        self.assertIn("-- code", changed)
        self.assertNotIn("local code=", changed)
        packed = obfuscation.randomize_identifiers("return table.pack(...).n\n", 7)
        self.assertIn(".n", packed)
        preserved = obfuscation.randomize_identifiers("f = f + 1\n", 7, preserve={"f"})
        self.assertIn("f = f + 1", preserved)

    def test_identifier_randomization_handles_concat_operator(self):
        changed = obfuscation.randomize_identifiers("return 'x'..code\n", 7)
        self.assertNotIn("..code", changed)
        self.assertIn("..v_", changed)


if __name__ == "__main__":
    unittest.main()

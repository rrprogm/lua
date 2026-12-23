import re
import unittest

from obfuscator import crypto, ir, obfuscation, outer, vm
from obfuscator.emitter_v2 import emit_program


class OuterCodecTests(unittest.TestCase):
    def test_reference_vectors(self):
        vectors = (
            (
                38,
                (4, 1, 0, 3, 2),
                "784e515953705b3a402f39675b6a762f47395b51506e6c2a4f2b565b6675",
                "8143838d7a82f91d81c04cfbf5950087f5953882a1618ff7",
            ),
            (
                33,
                (2, 3, 0, 1, 4),
                "534f4a6952326d4a74545a5d32685e5e3d6353406d5f68406c374f516442",
                "9a85398268009d8256808437ec8235cf97c113de8435cf97",
            ),
        )
        for subtract, order, encoded_hex, decoded_hex in vectors:
            encoded = bytes.fromhex(encoded_hex)
            decoded = bytes.fromhex(decoded_hex)
            self.assertEqual(outer.decode_outer(encoded, subtract, order), decoded)
            self.assertEqual(outer.encode_outer(decoded, subtract, order), encoded)

    def test_padding_round_trip(self):
        for length in range(40):
            data = bytes(range(length))
            encoded = outer.encode_outer(data)
            self.assertEqual(outer.decode_outer(encoded, length=length), data)

    def test_emitter_payload_round_trip(self):
        proto = ir.Proto(
            instructions=[
                ir.Instruction(vm.LOADK, 1, 1),
                ir.Instruction(vm.RETURN, 1, 1),
            ],
            constants=["hello", 42],
            reg_count=32,
        )
        program = ir.Program(protos=[proto], root=0)
        source = emit_program(
            program,
            self_host=False,
            self_modifying=False,
            lazy_strings=False,
            anti_tamper=False,
            randomize=False,
            luraph_outer=True,
        )
        match = re.search(r"Payload=\[(=*)\[", source)
        self.assertIsNotNone(match)
        equals = match.group(1)
        start = match.end()
        end = source.index("]" + equals + "]", start)
        wrapped = source[start:end].encode("ascii")
        self.assertTrue(wrapped.startswith(outer.PREFIX))
        length = int(re.search(r"PayloadLength=(\d+)", source).group(1))
        decoded = outer.decode_outer(wrapped[len(outer.PREFIX):], length=length)
        self.assertEqual(decoded, crypto.encrypt_payload(program, lazy_strings=False))
        self.assertEqual(crypto.decode_payload(decoded)[0]["constants"], ["hello", 42.0])

    def test_long_bracket_delimiter_handles_boundary_brackets(self):
        for data in (b"abc]", b"abc]=", b"abc]]", b"abc]=]="):
            literal = outer.lua_long_string(data)
            match = re.match(r"\[(=*)\[", literal)
            self.assertIsNotNone(match)
            closing = "]" + match.group(1) + "]"
            end = literal.index(closing, match.end())
            self.assertEqual(literal[match.end():end].encode("ascii"), data)
            self.assertEqual(end + len(closing), len(literal))

    def test_randomizer_preserves_long_bracket_payloads(self):
        literal = outer.lua_long_string(b"LPH%code]==]more")
        source = "Payload=" + literal + "\nlocal code=1"
        changed = obfuscation.randomize_identifiers(source, 7)
        self.assertIn(literal, changed)
        self.assertNotIn("local code=", changed)


if __name__ == "__main__":
    unittest.main()

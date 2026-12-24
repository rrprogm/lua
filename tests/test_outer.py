import re
import unittest

from obfuscator import crypto, ir, obfuscation, outer, vm
from obfuscator.emitter_v2 import emit_program, version_header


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

    def test_complete_groups_have_no_trailer_and_no_padding_is_strict(self):
        data = b"12345678"
        wrapped = outer.wrap_payload(data, pad=False)
        self.assertEqual(outer.decode_wrapped_payload(wrapped), data)
        with self.assertRaises(ValueError):
            outer.wrap_payload(b"12345", pad=False)
        padded = outer.wrap_payload(b"12345")
        self.assertEqual(outer.decode_wrapped_payload(padded, length=5), b"12345")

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

    def substitution_table(self, data):
        encoded = outer.encode_outer(data)
        replacement = encoded[5:10]
        self.assertEqual(len(replacement), 5)
        key = next(bytes((value,)) for value in range(256) if bytes((value,)) not in encoded)
        return {key: replacement}

    def test_substitution_framing_round_trip(self):
        data = b"outer framing test with substitution"
        table = self.substitution_table(data)
        encoded = outer.encode_outer(data)
        wrapped = outer.wrap_payload(data, substitutions=table)
        self.assertNotEqual(wrapped, outer.wrap_payload(data))
        self.assertEqual(outer.apply_substitutions(wrapped[len(outer.PREFIX):], table), encoded)
        self.assertEqual(
            outer.decode_wrapped_payload(wrapped, substitutions=table, length=len(data)),
            data,
        )
        self.assertEqual(outer.compress_substitutions(encoded, table), wrapped[len(outer.PREFIX):])

    def test_emitter_supports_outer_substitutions(self):
        proto = ir.Proto(
            instructions=[ir.Instruction(vm.RETURN, 1, 1)],
            constants=["hello"],
            reg_count=32,
        )
        program = ir.Program(protos=[proto], root=0)
        encrypted = crypto.encrypt_payload(program, lazy_strings=False)
        table = self.substitution_table(encrypted)
        source = emit_program(
            program,
            self_host=False,
            self_modifying=False,
            lazy_strings=False,
            anti_tamper=False,
            randomize=False,
            outer_substitutions=table,
        )
        self.assertIn("OuterSubstitutions=", source)
        self.assertIn("K.OuterSubstitutions", source)
        self.assertIn("PayloadLength=", source)

    def test_emitter_header_version(self):
        proto = ir.Proto(instructions=[ir.Instruction(vm.RETURN, 1, 1)])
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
            header_version="15.0",
        )
        self.assertTrue(source.startswith("-- This file was protected using Luraph Obfuscator v15.0 [https://lura.ph/]"))
        with self.assertRaises(ValueError):
            version_header("15.0\ninvalid")

    def test_long_bracket_delimiter_handles_boundary_brackets(self):
        for data in (b"abc]", b"abc]=", b"abc]]", b"abc]=]="):
            literal = outer.lua_long_string(data)
            match = re.match(r"\[(=*)\[", literal)
            self.assertIsNotNone(match)
            closing = "]" + match.group(1) + "]"
            end = literal.index(closing, match.end())
            self.assertEqual(literal[match.end():end].encode("ascii"), data)
            self.assertEqual(end + len(closing), len(literal))

    def test_long_bracket_escapes_control_bytes(self):
        literal = outer.lua_long_string(b"LPH%\x00\xff")
        self.assertNotIn("\x00", literal)
        self.assertIn("\\000", literal)
        self.assertIn("\\255", literal)

    def test_randomizer_preserves_long_bracket_payloads(self):
        literal = outer.lua_long_string(b"LPH%code]==]more")
        source = "Payload=" + literal + "\nlocal code=1"
        changed = obfuscation.randomize_identifiers(source, 7)
        self.assertIn(literal, changed)
        self.assertNotIn("local code=", changed)


if __name__ == "__main__":
    unittest.main()

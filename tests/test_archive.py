import unittest

from obfuscator import archive


class ArchiveTests(unittest.TestCase):
    def test_recovered_varint_vectors(self):
        vectors = {
            82: "52",
            225: "8161",
            1266: "8972",
            8556: "c26c",
            62522: "83ba68",
            6324737: "81828304",
        }
        for value, expected in vectors.items():
            encoded = archive.put_archive_varint(value)
            self.assertEqual(encoded.hex(), expected)
            self.assertEqual(archive.get_archive_varint(encoded), (value, len(encoded)))

    def test_wide_group_order(self):
        encoded = archive.put_archive_varint(62522, archive.WIDE_GROUP_ORDER)
        self.assertEqual(encoded.hex(), "83ba68")
        self.assertEqual(
            archive.get_archive_varint(encoded, group_order=archive.WIDE_GROUP_ORDER),
            (62522, 3),
        )
        header = archive.read_archive_header(
            bytes.fromhex("3f83ba68"),
            expected_length=62522,
            group_order=archive.WIDE_GROUP_ORDER,
        )
        self.assertEqual(header.kind, "binary")
        self.assertEqual(header.data_offset, 4)

    def test_standard_group_order_remains_available(self):
        encoded = archive.put_archive_varint(62522, archive.STANDARD_GROUP_ORDER)
        self.assertEqual(encoded.hex(), "83e83a")
        self.assertEqual(
            archive.get_archive_varint(encoded, group_order=archive.STANDARD_GROUP_ORDER),
            (62522, 3),
        )

    def test_recovered_string_block(self):
        source = bytes.fromhex(
            "013dd0fc45cbd5add99a0b81e5138824"
            "d8e637a139bf7d8cccc7bcfce4c72f20"
            "c053fe9c6f62e2cfb5632031dff69955"
            "fe0d1a011cd01778e92f49118d6fd587"
            "ade7973c0b8b8567879f8f54a3d948f5"
            "98a63ea23e30"
        )
        plain = b"Low level detected - anti-cheat may flag you. Recommend leveling up before proceeding."
        self.assertEqual(len(source), 86)
        self.assertEqual(archive.crypt_block(source, 140, 21, 57), plain)
        self.assertEqual(archive.crypt_block(plain, 140, 21, 57), source)
        self.assertEqual(archive.crypt_block(source, 140, 149, 185), plain)
        encoded = archive.encode_entry(plain, archive.STRING_TAG, 140, 21, 57)
        self.assertEqual(encoded, bytes.fromhex("b856") + source)
        header = archive.read_archive_header(encoded, expected_length=86)
        self.assertEqual(header.kind, "string")
        self.assertEqual(archive.decode_entry(encoded, header, 140, 21, 57), ("string", plain))

    def test_invalid_headers_and_parameters(self):
        with self.assertRaises(ValueError):
            archive.read_archive_header(b"\x00\x00")
        with self.assertRaises(ValueError):
            archive.put_archive_varint(-1)
        with self.assertRaises(ValueError):
            archive.crypt_block(b"x", 256, 0, 0)
        with self.assertRaises(ValueError):
            archive.put_archive_varint(62522, (0, 1))


if __name__ == "__main__":
    unittest.main()

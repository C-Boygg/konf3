import unittest
from pathlib import Path

from src.instructions import encode, format_fields, parse_program

SPEC = Path("examples/spec.asm")
FIELDS = [(29, 99, 9), (21, 2, 328, 13), (16, 12, 7), (20, 13, 7)]


class AssemblerTest(unittest.TestCase):
    def test_spec_fields(self):
        self.assertEqual(parse_program(SPEC.read_text()), FIELDS)
        self.assertEqual(format_fields(FIELDS[0]), "A=29, B=99, C=9")

    def test_bad_program(self):
        for line in ("unknown 1", "load 1", "read r0, 2048, r1",
                     "write r16, r0", "popcnt x1, r2", "load -1, r0"):
            with self.subTest(line=line):
                with self.assertRaisesRegex(ValueError, "строка 2"):
                    parse_program("\n" + line)

    def test_spec_bytes(self):
        expected = bytes.fromhex("7D 0C 00 09 55 90 D2 90 0F B4 0F")
        self.assertEqual(b"".join(map(encode, FIELDS)), expected)

import unittest
from pathlib import Path

from src.instructions import encode, format_fields, parse_program
from src.interpreter import run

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


class InterpreterTest(unittest.TestCase):
    def test_copy(self):
        source = Path("examples/copy.asm").read_text()
        memory = run(b"".join(map(encode, parse_program(source))))
        self.assertEqual(memory[512:518], [11, 42, 999, 11, 42, 999])

    def test_unified_memory(self):
        source = "read r0, 0, r1\nload 100, r2\nwrite r1, r2"
        program = b"".join(map(encode, parse_program(source)))
        self.assertEqual(run(program)[100], program[0])

    def test_truncated(self):
        with self.assertRaisesRegex(ValueError, "неполная команда"):
            run(bytes.fromhex("7D 0C"))

    def test_popcnt(self):
        source = Path("examples/popcnt.asm").read_text()
        memory = run(b"".join(map(encode, parse_program(source))))
        self.assertEqual(memory[512], 4)

    def test_vectors(self):
        expected = [
            [0, 1, 1, 2, 1, 2, 2, 3, 1, 2],
            [1] * 10,
            list(range(10, 0, -1)),
        ]
        for number, result in enumerate(expected, 1):
            with self.subTest(number=number):
                path = Path(f"examples/vector_{number}.asm")
                program = parse_program(path.read_text())
                memory = run(b"".join(map(encode, program)))
                self.assertEqual(memory[522:532], result)

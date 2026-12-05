"""Проверки ассемблера, кодировщика и интерпретатора УВМ."""

import json
import tempfile
import unittest
from pathlib import Path

from src.instructions import encode, format_fields, parse_program
from src.interpreter import dump_memory, run

ROOT = Path(__file__).resolve().parents[1]
SPEC_FIELDS = [
    (24, 830, 3),
    (5, 6, 5, 113),
    (123, 5, 3),
    (3, 6, 3),
]
SPEC_BYTES = bytes.fromhex("18 9F 19 05 37 0E 00 FB 0E 03 0F")


class AssemblerTests(unittest.TestCase):
    """Проверяет CSV-разбор и формирование машинного кода."""

    def test_specification_fields(self):
        """Проверяет кортежи полей на эталонном файле."""
        source = (ROOT / "examples/spec.asm").read_text(encoding="utf-8")
        self.assertEqual(parse_program(source), SPEC_FIELDS)

    def test_specification_bytes(self):
        """Сверяет машинные байты со спецификацией варианта."""
        binary = b"".join(encode(item) for item in SPEC_FIELDS)
        self.assertEqual(binary, SPEC_BYTES)

    def test_field_format(self):
        """Проверяет человекочитаемый вывод полей команды."""
        self.assertEqual(
            format_fields(SPEC_FIELDS[1]),
            "A=5, B=6, C=5, D=113",
        )

    def test_all_opcodes_and_sizes(self):
        """Проверяет кодирование каждой команды с нужным размером."""
        program = parse_program("""load,1,r0
read,r1,r0,2
write,r0,r1
sgn,r0,r1
""")
        self.assertEqual([len(encode(row)) for row in program], [3, 4, 2, 2])

    def test_signed_load_constant(self):
        """Проверяет границы знаковой константы загрузки."""
        program = parse_program("load,-2048,r7\nload,2047,r0")
        self.assertEqual(program, [(24, 2048, 7), (24, 2047, 0)])

    def test_invalid_operands(self):
        """Отклоняет недопустимые команды и значения операндов."""
        cases = [
            "unknown,1,r0",
            "load,4096,r0",
            "load,-2049,r0",
            "load,1,r8",
            "read,r0,r1,16384",
            "write,r0",
            "sgn,0,r1",
        ]
        for line in cases:
            with self.subTest(line=line):
                with self.assertRaises(ValueError):
                    parse_program(line)

    def test_comments_and_whitespace(self):
        """Пропускает пустые строки и строки-комментарии."""
        program = parse_program(" # test\n load, 830, r3 \n\n")
        self.assertEqual(program, [(24, 830, 3)])


class InterpreterTests(unittest.TestCase):
    """Проверяет исполнение команд и модель общей памяти."""

    def run_example(self, name):
        """Собирает и исполняет пример из каталога examples."""
        source = (ROOT / "examples" / name).read_text(encoding="utf-8")
        return run(b"".join(encode(row) for row in parse_program(source)))

    def test_load_and_memory_copy(self):
        """Проверяет загрузку констант и копирование массива."""
        memory = self.run_example("copy.asm")
        self.assertEqual(memory[512:518], [11, 42, 999, 11, 42, 999])

    def test_sgn_values(self):
        """Проверяет результат sgn для трёх знаков числа."""
        memory = self.run_example("sgn.asm")
        self.assertEqual(memory[512:518], [-45, 0, 45, -1, 0, 1])

    def test_read_uses_register_plus_offset(self):
        """Проверяет чтение из адреса базы с добавленным смещением."""
        memory = self.run_example("copy.asm")
        self.assertEqual(memory[512:515], [11, 42, 999])

    def test_unified_memory_reads_machine_bytes(self):
        """Проверяет чтение командных байтов из общей памяти."""
        source = "read,r1,r0,0\nload,100,r2\nwrite,r2,r1"
        code = b"".join(encode(row) for row in parse_program(source))
        self.assertEqual(run(code)[100], code[0])

    def test_three_sgn_vectors(self):
        """Проверяет поэлементное вычисление для трёх векторов."""
        expected = [
            [-1, -1, 0, 1, 1, -1, 1, -1, 1, 1],
            [1] * 10,
            [0, -1, 1, -1, 1, -1, 1, -1, 1, -1],
        ]
        for index, result in enumerate(expected, 1):
            with self.subTest(vector=index):
                memory = self.run_example(f"vector_{index}.asm")
                self.assertEqual(memory[522:532], result)

    def test_json_memory_dump(self):
        """Проверяет формат и значения JSON-дампа памяти."""
        memory = self.run_example("sgn.asm")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "memory.json"
            dump_memory(memory, 515, 517, output)
            data = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(data["start"], 515)
        self.assertEqual([cell["value"] for cell in data["cells"]], [-1, 0, 1])

    def test_read_base_and_displacement(self):
        """Читает значение по сумме регистра базы и смещения."""
        source = """load,600,r0
load,123,r1
write,r0,r1
load,0,r0
read,r2,r0,600
load,601,r3
write,r3,r2
"""
        program = parse_program(source)
        memory = run(b"".join(encode(row) for row in program))
        self.assertEqual(memory[601], 123)

    def test_cli_assembler_test_mode(self):
        """Проверяет CLI ассемблера и вывод машинных байтов."""
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "program.bin"
            source = ROOT / "examples" / "spec.asm"
            result = subprocess.run(
                [sys.executable, "-m", "src.assembler", str(source),
                 str(output), "--test"],
                capture_output=True,
                text=True,
                cwd=ROOT,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("A=24, B=830, C=3", result.stdout)
            self.assertIn("0x18, 0x9F, 0x19", result.stdout)
            self.assertEqual(output.read_bytes(), SPEC_BYTES)

    def test_cli_interpreter_writes_json(self):
        """Проверяет запуск интерпретатора и создание JSON-файла."""
        import subprocess
        import sys

        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "program.bin"
            output = Path(directory) / "memory.json"
            source = (ROOT / "examples" / "sgn.asm").read_text(
                encoding="utf-8"
            )
            binary.write_bytes(
                b"".join(encode(row) for row in parse_program(source))
            )
            result = subprocess.run(
                [sys.executable, "-m", "src.interpreter", str(binary),
                 str(output), "515", "517"],
                capture_output=True,
                text=True,
                cwd=ROOT,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(output.read_text(encoding="utf-8"))
            values = [cell["value"] for cell in data["cells"]]
            self.assertEqual(values, [-1, 0, 1])

    def test_truncated_instruction(self):
        """Отклоняет программу с неполной последней инструкцией."""
        with self.assertRaisesRegex(ValueError, "неполная команда"):
            run(bytes.fromhex("18 9F"))


if __name__ == "__main__":
    unittest.main()

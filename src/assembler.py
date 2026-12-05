"""CLI-ассемблер CSV-программы в машинный код УВМ."""

import argparse
from pathlib import Path

from src.instructions import encode, format_fields, parse_program


def show_test(program):
    """Печатает промежуточные поля и байты каждой инструкции."""
    for fields in program:
        print(format_fields(fields))
        data = encode(fields)
        print(", ".join(f"0x{byte:02X}" for byte in data))


def main():
    """Читает аргументы, ассемблирует файл и сохраняет машинный код."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ")
    parser.add_argument("source", type=Path, help="CSV-файл программы")
    parser.add_argument("output", type=Path, help="выходной бинарный файл")
    parser.add_argument(
        "--test", action="store_true", help="вывести поля и байты"
    )
    args = parser.parse_args()
    try:
        source = args.source.read_text(encoding="utf-8")
        program = parse_program(source)
        binary = b"".join(encode(fields) for fields in program)
        args.output.write_bytes(binary)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")
    if args.test:
        show_test(program)
    print(f"Размер бинарного файла: {len(binary)} байт")


if __name__ == "__main__":
    main()

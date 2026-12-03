import argparse
from pathlib import Path

from src.instructions import format_fields, parse_program


def main():
    parser = argparse.ArgumentParser(description="Ассемблер УВМ")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--test", action="store_true")
    args = parser.parse_args()
    try:
        program = parse_program(args.source.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")
    if args.test:
        for fields in program:
            print(format_fields(fields))


if __name__ == "__main__":
    main()

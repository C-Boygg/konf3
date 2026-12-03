import argparse
from pathlib import Path

from src.instructions import encode, format_fields, parse_program


def main():
    parser = argparse.ArgumentParser(description="Ассемблер УВМ")
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--test", action="store_true")
    parser.add_argument("--fields", action="store_true")
    args = parser.parse_args()
    try:
        program = parse_program(args.source.read_text(encoding="utf-8"))
        args.output.write_bytes(b"".join(map(encode, program)))
    except (OSError, ValueError) as error:
        parser.exit(1, f"Ошибка: {error}\n")
    print(f"Команд: {len(program)}")
    if args.fields:
        for fields in program:
            print(format_fields(fields))
    if args.test:
        for fields in program:
            print(", ".join(f"0x{byte:02X}" for byte in encode(fields)))


if __name__ == "__main__":
    main()

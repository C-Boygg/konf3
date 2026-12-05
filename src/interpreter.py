"""Интерпретатор машинного кода учебной виртуальной машины."""

import argparse
import json
from pathlib import Path

from src.instructions import BY_OPCODE, REGISTER_COUNT, decode

LOAD = BY_OPCODE[24][0]
READ = BY_OPCODE[5][0]
WRITE = BY_OPCODE[123][0]
SGN = BY_OPCODE[3][0]
MEMORY_SIZE = 1 << 20


def check_address(address, memory):
    """Проверяет адрес ячейки объединённой памяти."""
    if not 0 <= address < len(memory):
        raise ValueError(f"адрес вне памяти: {address}")


def sign(value):
    """Возвращает знак целого числа: -1, 0 или 1."""
    return (value > 0) - (value < 0)


def execute(fields, registers, memory):
    """Выполняет одну инструкцию над регистрами и общей памятью."""
    opcode, first, second, *extra = fields
    if opcode == LOAD:
        value = first
        if value & (1 << 11):
            value -= 1 << 12
        registers[second] = value
    elif opcode == READ:
        address = registers[second] + extra[0]
        check_address(address, memory)
        registers[first] = memory[address]
    elif opcode == WRITE:
        address = registers[first]
        check_address(address, memory)
        memory[address] = registers[second]
    elif opcode == SGN:
        address = registers[first]
        check_address(address, memory)
        memory[address] = sign(registers[second])
    else:
        raise ValueError(f"неподдерживаемая команда: {opcode}")


def run(program):
    """Исполняет программу и возвращает объединённую память УВМ."""
    if not program or len(program) > MEMORY_SIZE:
        raise ValueError("недопустимый размер программы")
    memory = list(program) + [0] * (MEMORY_SIZE - len(program))
    registers = [0] * REGISTER_COUNT
    position = 0
    while position < len(program):
        fields, size = decode(memory, position, len(program))
        execute(fields, registers, memory)
        position += size
    return memory


def dump_memory(memory, start, end, output):
    """Сохраняет указанный диапазон памяти в JSON."""
    if not 0 <= start <= end < len(memory):
        raise ValueError("недопустимый диапазон адресов")
    cells = [
        {"address": address, "value": memory[address]}
        for address in range(start, end + 1)
    ]
    data = {"start": start, "end": end, "cells": cells}
    output.write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def main():
    """Запускает интерпретатор из командной строки."""
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ")
    parser.add_argument("program", type=Path, help="машинный файл")
    parser.add_argument("output", type=Path, help="JSON-дамп памяти")
    parser.add_argument("start", type=int, help="начальный адрес дампа")
    parser.add_argument("end", type=int, help="конечный адрес дампа")
    args = parser.parse_args()
    try:
        memory = run(args.program.read_bytes())
        dump_memory(memory, args.start, args.end, args.output)
    except (OSError, ValueError, IndexError) as error:
        parser.exit(1, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()

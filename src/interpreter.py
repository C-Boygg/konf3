import argparse
from pathlib import Path
from xml.etree import ElementTree as ET

from src.instructions import FORMATS, REGISTER_COUNT, decode

LOAD = FORMATS["load"][0]
READ = FORMATS["read"][0]
WRITE = FORMATS["write"][0]
POPCNT = FORMATS["popcnt"][0]
MEMORY_SIZE = 1 << 20


def execute(fields, registers, memory):
    opcode, src, dst, *extra = fields
    if opcode == LOAD:
        registers[dst] = src
    elif opcode == READ:
        registers[extra[0]] = memory[registers[src] + dst]
    elif opcode == WRITE:
        memory[registers[dst]] = registers[src]
    elif opcode == POPCNT:
        memory[registers[dst]] = registers[src].bit_count()
    else:
        raise ValueError(f"неподдерживаемая команда: {opcode}")


def run(program):
    if len(program) > MEMORY_SIZE:
        raise ValueError("программа не помещается в память")
    memory = list(program) + [0] * (MEMORY_SIZE - len(program))
    registers = [0] * REGISTER_COUNT
    position = 0
    while position < len(program):
        fields, size = decode(memory, position, len(program))
        execute(fields, registers, memory)
        position += size
    return memory


def dump_memory(memory, start, end, output):
    if not 0 <= start <= end < len(memory):
        raise ValueError("недопустимый диапазон адресов")
    root = ET.Element("memory", start=str(start), end=str(end))
    for address in range(start, end + 1):
        cell = ET.SubElement(root, "cell", address=str(address))
        cell.text = str(memory[address])
    ET.indent(root)
    ET.ElementTree(root).write(output, encoding="utf-8", xml_declaration=True)


def main():
    parser = argparse.ArgumentParser(description="Интерпретатор УВМ")
    parser.add_argument("program", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("start", type=int)
    parser.add_argument("end", type=int)
    args = parser.parse_args()
    try:
        memory = run(args.program.read_bytes())
        dump_memory(memory, args.start, args.end, args.output)
    except (OSError, ValueError, IndexError) as error:
        parser.exit(1, f"Ошибка: {error}\n")


if __name__ == "__main__":
    main()

"""Описания, разбор и кодирование инструкций учебной виртуальной машины."""

import csv


FORMATS = {
    "load": (24, 3, (12, 3), (False, True)),
    "read": (5, 4, (3, 3, 14), (True, True, False)),
    "write": (123, 2, (3, 3), (True, True)),
    "sgn": (3, 2, (3, 3), (True, True)),
}
BY_OPCODE = {item[0]: item for item in FORMATS.values()}
REGISTER_COUNT = 8
OPCODE_BITS = 7


def parse_operand(token, width, is_register, is_signed=False):
    """Преобразует операнд CSV в число или индекс регистра."""
    token = token.strip()
    if is_register:
        if not token.startswith("r"):
            raise ValueError(f"ожидался регистр: {token}")
        token = token[1:]
    try:
        value = int(token, 0) if token.lower().startswith("0x") else int(token)
    except ValueError as error:
        raise ValueError(f"неверный операнд: {token}") from error
    if is_register and not 0 <= value < REGISTER_COUNT:
        raise ValueError(f"неверный номер регистра: r{value}")
    if not is_register:
        minimum = -(1 << (width - 1)) if is_signed else 0
        maximum = (1 << (width - 1)) - 1 if is_signed else (1 << width) - 1
        if not minimum <= value <= maximum:
            raise ValueError(f"число {value} не помещается в {width} бит")
        return value & ((1 << width) - 1)
    return value


def parse_line(line):
    """Разбирает одну CSV-строку в кортеж полей A, B, C и D."""
    try:
        parts = next(csv.reader([line], skipinitialspace=True))
    except csv.Error as error:
        raise ValueError(f"ошибка CSV: {error}") from error
    parts = [part.strip() for part in parts]
    if not parts or not parts[0]:
        raise ValueError("пустая команда")
    name = parts[0].lower()
    if name not in FORMATS:
        raise ValueError(f"неизвестная команда: {name}")
    opcode, _, widths, registers = FORMATS[name]
    operands = parts[1:]
    if len(operands) != len(widths):
        raise ValueError(f"{name}: ожидается операндов: {len(widths)}")
    values = [
        parse_operand(
            token,
            width,
            is_register,
            is_signed=name == "load" and index == 0,
        )
        for index, (token, width, is_register) in enumerate(
            zip(operands, widths, registers)
        )
    ]
    return (opcode, *values)


def parse_program(source):
    """Разбирает исходный CSV-текст и возвращает список инструкций."""
    program = []
    for line_number, line in enumerate(source.splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        try:
            program.append(parse_line(line))
        except ValueError as error:
            raise ValueError(f"строка {line_number}: {error}") from error
    if not program:
        raise ValueError("программа не содержит команд")
    return program


def format_fields(fields):
    """Форматирует промежуточное представление как поля A, B, C и D."""
    return ", ".join(
        f"{name}={value}" for name, value in zip("ABCD", fields)
    )


def encode(fields):
    """Упаковывает одну инструкцию в little-endian байты."""
    opcode, *operands = fields
    _, size, widths, _ = BY_OPCODE[opcode]
    word = opcode
    shift = OPCODE_BITS
    for value, width in zip(operands, widths):
        word |= value << shift
        shift += width
    return word.to_bytes(size, "little")


def encode_program(program):
    """Преобразует список инструкций в единый машинный код."""
    return b"".join(encode(fields) for fields in program)


def decode(memory, position, program_size):
    """Декодирует инструкцию из объединённой памяти УВМ."""
    if position >= program_size:
        raise ValueError(f"неполная команда по адресу {position}")
    opcode = memory[position] & ((1 << OPCODE_BITS) - 1)
    if opcode not in BY_OPCODE:
        raise ValueError(f"неизвестный код {opcode} по адресу {position}")
    _, size, widths, _ = BY_OPCODE[opcode]
    if position + size > program_size:
        raise ValueError(f"неполная команда по адресу {position}")
    cells = memory[position:position + size]
    if any(not 0 <= cell <= 0xFF for cell in cells):
        raise ValueError(f"повреждена команда по адресу {position}")
    word = int.from_bytes(bytes(cells), "little") >> OPCODE_BITS
    fields = [opcode]
    for width in widths:
        fields.append(word & ((1 << width) - 1))
        word >>= width
    if word:
        raise ValueError(f"зарезервированные биты по адресу {position}")
    return tuple(fields), size

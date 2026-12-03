FORMATS = {
    "load": (29, 4, (19, 4), (False, True)),
    "read": (21, 3, (4, 11, 4), (True, False, True)),
    "write": (16, 2, (4, 4), (True, True)),
    "popcnt": (20, 2, (4, 4), (True, True)),
}
REGISTER_COUNT = 16
OPCODE_BITS = 5


def parse_operand(token, width, register):
    token = token.strip()
    if register:
        if not token.startswith("r"):
            raise ValueError(f"ожидался регистр: {token}")
        token = token[1:]
        if not token.isdecimal():
            raise ValueError(f"неверный регистр: r{token}")
    value = int(token, 16 if token.lower().startswith("0x") else 10)
    if not 0 <= value < 1 << width:
        raise ValueError(f"число {value} не помещается в {width} бит")
    return value


def parse_line(line):
    parts = line.split(maxsplit=1)
    name = parts[0].lower()
    if name not in FORMATS:
        raise ValueError(f"неизвестная команда: {name}")
    opcode, _, widths, registers = FORMATS[name]
    operands = parts[1].split(",") if len(parts) == 2 else []
    if len(operands) != len(widths):
        raise ValueError(f"{name}: ожидается аргументов: {len(widths)}")
    fields = tuple(
        parse_operand(token, width, register)
        for token, width, register in zip(operands, widths, registers)
    )
    return (opcode, *fields)


def parse_program(source):
    program = []
    for line_no, line in enumerate(source.splitlines(), 1):
        if line.strip():
            try:
                program.append(parse_line(line))
            except ValueError as error:
                raise ValueError(f"строка {line_no}: {error}") from error
    return program


def format_fields(fields):
    return ", ".join(
        f"{name}={value}" for name, value in zip("ABCD", fields)
    )


BY_OPCODE = {format_[0]: format_ for format_ in FORMATS.values()}


def encode(fields):
    opcode, *operands = fields
    _, size, widths, _ = BY_OPCODE[opcode]
    word = opcode
    shift = OPCODE_BITS
    for value, width in zip(operands, widths):
        word |= value << shift
        shift += width
    return word.to_bytes(size, "little")

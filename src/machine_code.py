"""Кодирование и декодирование команд УВМ варианта 15."""

from assembler import OPERAND_BITS, Instruction, Opcode


OPERAND_SHIFT = 6
OPCODE_MASK = (1 << OPERAND_SHIFT) - 1
MAX_BYTE = 0xFF
INSTRUCTION_SIZES = {
    Opcode.LOAD_CONSTANT: 4,
    Opcode.READ_MEMORY: 1,
    Opcode.WRITE_MEMORY: 3,
    Opcode.REMAINDER: 3,
}


class MachineCodeError(ValueError):
    """Недопустимая команда в памяти УВМ."""


def encode_instruction(instruction: Instruction) -> bytes:
    """Разместить поля в машинном слове и вернуть его младшие байты."""
    word = int(instruction.opcode)
    if instruction.operand is not None:
        word |= instruction.operand << OPERAND_SHIFT
    return word.to_bytes(INSTRUCTION_SIZES[instruction.opcode], "little")


def decode_instruction(
    memory: list[int], address: int, program_size: int
) -> tuple[Instruction, int]:
    """Восстановить команду из памяти и вернуть адрес следующей команды."""
    first_byte = memory[address]
    if not 0 <= first_byte <= MAX_BYTE:
        raise MachineCodeError(f"Адрес {address}: ожидался байт команды.")
    opcode_value = first_byte & OPCODE_MASK
    try:
        opcode = Opcode(opcode_value)
    except ValueError as exc:
        raise MachineCodeError(
            f"Адрес {address}: неизвестный код операции {opcode_value}."
        ) from exc

    next_address = address + INSTRUCTION_SIZES[opcode]
    if next_address > program_size:
        raise MachineCodeError(f"Адрес {address}: команда обрезана.")
    try:
        command = bytes(memory[address:next_address])
    except ValueError as exc:
        raise MachineCodeError(
            f"Адрес {address}: ожидались байты команды."
        ) from exc

    operand = int.from_bytes(command, "little") >> OPERAND_SHIFT
    width = OPERAND_BITS[opcode]
    if operand >= (1 << width):
        raise MachineCodeError(
            f"Адрес {address}: резервные биты команды должны быть нулевыми."
        )
    return Instruction(opcode, operand if width else None), next_address

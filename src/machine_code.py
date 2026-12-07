"""Кодирование команд УВМ варианта 15."""

from assembler import Instruction, Opcode


OPERAND_SHIFT = 6
INSTRUCTION_SIZES = {
    Opcode.LOAD_CONSTANT: 4,
    Opcode.READ_MEMORY: 1,
    Opcode.WRITE_MEMORY: 3,
    Opcode.REMAINDER: 3,
}


def encode_instruction(instruction: Instruction) -> bytes:
    """Разместить поля в машинном слове и вернуть его младшие байты."""
    word = int(instruction.opcode)
    if instruction.operand is not None:
        word |= instruction.operand << OPERAND_SHIFT
    return word.to_bytes(INSTRUCTION_SIZES[instruction.opcode], "little")

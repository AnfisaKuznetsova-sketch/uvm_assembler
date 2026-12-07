"""Разбор алгебраического синтаксиса УВМ варианта 15."""

import re
from dataclasses import dataclass
from enum import IntEnum
from typing import Optional


class Opcode(IntEnum):
    """Значения поля A по спецификации УВМ."""

    LOAD_CONSTANT = 16
    READ_MEMORY = 19
    WRITE_MEMORY = 54
    REMAINDER = 20


@dataclass(frozen=True)
class Instruction:
    """Промежуточное представление одной команды."""

    opcode: Opcode
    operand: Optional[int] = None

    def format_fields(self) -> str:
        """Представить поля A и B в формате контрольного примера."""
        fields = f"A={int(self.opcode)}"
        if self.operand is not None:
            fields += f", B={self.operand}"
        return f"({fields})"


class AssemblyError(ValueError):
    """Синтаксическая ошибка или недопустимое значение операнда."""


CONSTANT_BITS = 23
ADDRESS_BITS = 16
OPERAND_BITS = {
    Opcode.LOAD_CONSTANT: CONSTANT_BITS,
    Opcode.READ_MEMORY: 0,
    Opcode.WRITE_MEMORY: ADDRESS_BITS,
    Opcode.REMAINDER: ADDRESS_BITS,
}
DECIMAL = r"(-?[0-9]+)"

RULES = (
    (re.compile(rf"acc\s*=\s*{DECIMAL}"), Opcode.LOAD_CONSTANT),
    (re.compile(r"acc\s*=\s*mem\s*\[\s*acc\s*\]"), Opcode.READ_MEMORY),
    (re.compile(rf"mem\s*\[\s*{DECIMAL}\s*\]\s*=\s*acc"), Opcode.WRITE_MEMORY),
    (
        re.compile(rf"acc\s*=\s*acc\s*%\s*mem\s*\[\s*{DECIMAL}\s*\]"),
        Opcode.REMAINDER,
    ),
)


def parse_operand(decimal: str, bit_width: int, line_number: int) -> int:
    """Проверить, что десятичное число помещается в поле B."""
    maximum = (1 << bit_width) - 1
    error = f"Строка {line_number}: поле B должно быть от 0 до {maximum}."
    try:
        operand = int(decimal)
    except ValueError as exc:
        raise AssemblyError(error) from exc
    if not 0 <= operand <= maximum:
        raise AssemblyError(error)
    return operand


def parse_instruction(text: str, line_number: int) -> Instruction:
    """Разобрать одну строку без комментария и крайних пробелов."""
    for pattern, opcode in RULES:
        match = pattern.fullmatch(text)
        if match is None:
            continue
        bit_width = OPERAND_BITS[opcode]
        if not bit_width:
            return Instruction(opcode)
        return Instruction(
            opcode, parse_operand(match.group(1), bit_width, line_number)
        )
    raise AssemblyError(f"Строка {line_number}: неверная команда: {text}")


def parse_program(source: str) -> list[Instruction]:
    """Преобразовать текст программы в список команд по порядку."""
    instructions = []
    for line_number, line in enumerate(source.splitlines(), start=1):
        text = line.partition("#")[0].strip()
        if text:
            instructions.append(parse_instruction(text, line_number))
    return instructions

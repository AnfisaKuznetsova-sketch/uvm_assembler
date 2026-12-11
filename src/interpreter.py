"""Интерпретатор УВМ и сохранение дампа общей памяти."""

import argparse
import xml.etree.ElementTree as element_tree
from pathlib import Path
from typing import Optional

from assembler import ADDRESS_BITS, Instruction, Opcode
from machine_code import MachineCodeError, decode_instruction
from output_file import write_binary


MEMORY_SIZE = 1 << ADDRESS_BITS


class ExecutionError(ValueError):
    """Ошибка при исполнении программы УВМ."""


def execute_program(program: bytes) -> list[int]:
    """Загрузить двоичную программу, выполнить её и вернуть память."""
    program_size = len(program)
    if program_size > MEMORY_SIZE:
        raise ExecutionError(f"Размер программы превышает {MEMORY_SIZE} байт.")

    memory = [0] * MEMORY_SIZE
    memory[:program_size] = program
    accumulator = 0
    address = 0
    while address < program_size:
        instruction, next_address = decode_instruction(
            memory, address, program_size
        )
        if instruction.opcode is Opcode.LOAD_CONSTANT:
            assert instruction.operand is not None
            accumulator = instruction.operand
        elif instruction.opcode is Opcode.READ_MEMORY:
            if not 0 <= accumulator < MEMORY_SIZE:
                raise ExecutionError(
                    f"Команда по адресу {address}: "
                    f"адрес чтения {accumulator} вне памяти."
                )
            accumulator = memory[accumulator]
        elif instruction.opcode is Opcode.WRITE_MEMORY:
            assert instruction.operand is not None
            memory[instruction.operand] = accumulator
        else:
            accumulator = execute_remainder(
                instruction, memory, accumulator, address
            )
        address = next_address
    return memory


def execute_remainder(
    instruction: Instruction, memory: list[int], accumulator: int, address: int
) -> int:
    """Вычислить остаток от деления аккумулятора на значение из памяти."""
    assert instruction.opcode is Opcode.REMAINDER
    assert instruction.operand is not None
    divisor = memory[instruction.operand]
    if divisor == 0:
        raise ExecutionError(
            f"Деление на ноль в команде по адресу {address}. "
            f"В ячейке {instruction.operand} хранится 0."
        )
    return accumulator % divisor


def parse_range(value: str) -> tuple[int, int]:
    """Разобрать включительный диапазон адресов из параметра CLI."""
    try:
        start, end = map(int, value.split(":"))
    except ValueError as exc:
        message = "Ожидается диапазон НАЧАЛО:КОНЕЦ."
        raise argparse.ArgumentTypeError(message) from exc
    if not 0 <= start <= end < MEMORY_SIZE:
        raise argparse.ArgumentTypeError(
            f"Требуется диапазон 0 <= начало <= конец <= {MEMORY_SIZE - 1}."
        )
    return start, end


def save_dump(memory: list[int], start: int, end: int, output: Path) -> None:
    """Записать значения выбранных ячеек в XML-файл UTF-8."""
    root = element_tree.Element("memory", start=str(start), end=str(end))
    for address in range(start, end + 1):
        cell = element_tree.SubElement(root, "cell", address=str(address))
        cell.text = str(memory[address])
    element_tree.indent(root)
    dump = element_tree.tostring(root, encoding="utf-8", xml_declaration=True)
    write_binary(output, (dump, b"\n"))


def build_parser() -> argparse.ArgumentParser:
    """Описать параметры командной строки интерпретатора."""
    parser = argparse.ArgumentParser(
        description="Интерпретатор УВМ, вариант 15"
    )
    parser.add_argument(
        "--input", type=Path, required=True, help="Бинарный файл"
    )
    parser.add_argument("--output", type=Path, required=True, help="XML-дамп")
    parser.add_argument(
        "--range",
        type=parse_range,
        required=True,
        metavar="НАЧАЛО:КОНЕЦ",
        help="Диапазон адресов памяти включительно",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """Прочитать машинный код, выполнить его и сохранить XML-дамп."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.input.resolve() == args.output.resolve():
            parser.error("Пути к бинарному файлу и XML-дампу совпадают.")
        with args.input.open("rb") as source:
            program = source.read(MEMORY_SIZE + 1)
        memory = execute_program(program)
        start, end = args.range
        save_dump(memory, start, end, args.output)
    except (OSError, ExecutionError, MachineCodeError) as exc:
        parser.error(str(exc))

    print(f"Дамп памяти {start}:{end} сохранён в {args.output}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

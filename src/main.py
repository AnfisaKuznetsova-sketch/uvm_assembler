"""Точка входа ассемблера УВМ."""

import argparse
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Optional

from assembler import AssemblyError, parse_program
from machine_code import encode_instruction


def build_parser() -> argparse.ArgumentParser:
    """Описать параметры командной строки ассемблера."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ, вариант 15")
    parser.add_argument("--input", type=Path, required=True, help="Исходник")
    parser.add_argument(
        "--output", type=Path, required=True, help="Путь к двоичному файлу"
    )
    parser.add_argument(
        "--test-mode", action="store_true", help="Вывести байты команд"
    )
    return parser


def write_binary(output: Path, commands: list[bytes]) -> None:
    """Записать команды целиком перед заменой выходного файла."""
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="wb", dir=output.parent, prefix=".uvm-", delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.writelines(commands)
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def main(argv: Optional[list[str]] = None) -> int:
    """Собрать исходник, записать двоичный файл и вывести итог."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        source = args.input.read_text(encoding="utf-8-sig")
        instructions = parse_program(source)
        commands = [encode_instruction(item) for item in instructions]
        if args.input.resolve() == args.output.resolve():
            parser.error("Пути к исходному и двоичному файлам совпадают.")
        write_binary(args.output, commands)
    except UnicodeError:
        parser.error(f"Исходник должен быть в кодировке UTF-8: {args.input}")
    except (OSError, AssemblyError) as exc:
        parser.error(str(exc))

    print(f"Ассемблировано команд: {len(commands)}")
    if args.test_mode:
        for command in commands:
            print(", ".join(f"0x{byte:02X}" for byte in command))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

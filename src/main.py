"""Точка входа ассемблера УВМ."""

import argparse
from pathlib import Path
from typing import Optional

from assembler import AssemblyError, parse_program


def build_parser() -> argparse.ArgumentParser:
    """Описать параметры командной строки ассемблера."""
    parser = argparse.ArgumentParser(description="Ассемблер УВМ, вариант 15")
    parser.add_argument("--input", type=Path, required=True, help="Исходник")
    parser.add_argument(
        "--output", type=Path, required=True, help="Путь к двоичному файлу"
    )
    parser.add_argument(
        "--test-mode", action="store_true", help="Вывести поля команд"
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """Прочитать исходник и вывести его поля в тестовом режиме."""
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        source = args.input.read_text(encoding="utf-8-sig")
        instructions = parse_program(source)
    except UnicodeError:
        parser.error(f"Исходник должен быть в кодировке UTF-8: {args.input}")
    except (OSError, AssemblyError) as exc:
        parser.error(str(exc))

    if args.test_mode:
        for instruction in instructions:
            print(instruction.format_fields())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

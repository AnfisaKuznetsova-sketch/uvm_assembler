"""Запись результата ассемблера или интерпретатора."""

from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Iterable


def write_binary(output: Path, chunks: Iterable[bytes]) -> None:
    """Записать данные целиком перед заменой выходного файла."""
    temporary_path = None
    try:
        with NamedTemporaryFile(
            mode="wb", dir=output.parent, prefix=".uvm-", delete=False
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.writelines(chunks)
        temporary_path.replace(output)
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

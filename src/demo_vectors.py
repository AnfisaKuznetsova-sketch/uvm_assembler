"""Сборка и выполнение трёх примеров для пятого этапа."""

import xml.etree.ElementTree as element_tree
from pathlib import Path

from interpreter import main as interpret
from main import main as assemble


VECTOR_SIZE = 9
FIRST_ADDRESS = 300
RESULT_ADDRESS = FIRST_ADDRESS + 2 * VECTOR_SIZE
LAST_ADDRESS = RESULT_ADDRESS + VECTOR_SIZE - 1


def run_example(source: Path, output: Path) -> None:
    """Собрать исходник, сохранить дамп и вывести вектор результата."""
    binary = output / f"{source.stem}.bin"
    dump = output / f"{source.stem}.xml"
    print(source.name)
    assemble(["--input", str(source), "--output", str(binary)])
    interpret([
        "--input", str(binary), "--output", str(dump),
        "--range", f"{FIRST_ADDRESS}:{LAST_ADDRESS}",
    ])

    cells = element_tree.parse(dump).getroot().findall("cell")
    result = [
        int(cell.text) for cell in cells
        if int(cell.attrib["address"]) >= RESULT_ADDRESS
    ]
    print(f"C = {result}")


def main() -> None:
    """Выполнить все три примера и сохранить их в папке output."""
    project = Path(__file__).resolve().parents[1]
    fixtures = project / "tests" / "fixtures"
    output = project / "output"
    output.mkdir(exist_ok=True)
    for number in range(1, 4):
        run_example(fixtures / f"vector_remainder_{number}.asm", output)


if __name__ == "__main__":
    main()

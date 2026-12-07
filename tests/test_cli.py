"""Проверки ассемблера через его командную строку."""

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SPECIFICATION = ROOT / "tests" / "fixtures" / "specification.asm"
SPECIFICATION_BYTES = bytes.fromhex("50 D6 00 00 13 76 46 00 14 ED 00")


class AssemblerTests(unittest.TestCase):
    """Контрольные примеры и проверки ошибок ассемблера."""

    def setUp(self):
        """Подготовить временные пути для входа и выхода."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "source file.asm"
        self.output = Path(directory.name) / "result file.bin"

    def invoke(self, *args):
        """Запустить CLI и сохранить оба потока вывода."""
        return subprocess.run(
            [sys.executable, str(ROOT / "src" / "main.py"), *args],
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            check=False,
        )

    def assemble(self, source, *flags):
        """Запустить ассемблер с обязательными путями."""
        return self.invoke(
            "--input", str(source), "--output", str(self.output), *flags
        )

    def write_source(self, text):
        """Сохранить текст программы для проверки."""
        self.source.write_text(text, encoding="utf-8")

    def test_specification_bytes(self):
        """Сверить вывод и двоичный файл с байтами из задания."""
        result = self.assemble(SPECIFICATION, "--test-mode")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "Ассемблировано команд: 4",
                "0x50, 0xD6, 0x00, 0x00",
                "0x13",
                "0x76, 0x46, 0x00",
                "0x14, 0xED, 0x00",
            ],
        )
        self.assertEqual(self.output.read_bytes(), SPECIFICATION_BYTES)

    def test_normal_run_replaces_existing_output(self):
        """Заменить существующий файл и вывести только число команд."""
        self.output.write_bytes(b"existing binary")
        result = self.assemble(SPECIFICATION)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "Ассемблировано команд: 4")
        self.assertEqual(self.output.read_bytes(), SPECIFICATION_BYTES)

    def test_whitespace_comments_and_boundary_values(self):
        """Проверить пробелы, комментарии и крайние допустимые операнды."""
        self.write_source(
            " # только комментарий\n\n"
            "\tacc = 0 # константа\n"
            "acc=8388607\n"
            "acc = mem [ acc ]\n"
            "mem [ 65535 ] = acc\n"
            "acc = acc%mem[0]\n"
        )
        result = self.assemble(self.source, "--test-mode")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.splitlines(),
            [
                "Ассемблировано команд: 5",
                "0x10, 0x00, 0x00, 0x00",
                "0xD0, 0xFF, 0xFF, 0x1F",
                "0x13",
                "0xF6, 0xFF, 0x3F",
                "0x14, 0x00, 0x00",
            ],
        )

    def test_invalid_syntax_reports_source_line(self):
        """Сообщить номер строки и завершиться без частичного вывода."""
        self.write_source("acc = 1\n# комментарий\nacc = mem[12]\n")
        self.output.write_bytes(SPECIFICATION_BYTES)
        result = self.assemble(self.source, "--test-mode")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Строка 3", result.stderr)
        self.assertIn("acc = mem[12]", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.output.read_bytes(), SPECIFICATION_BYTES)

    def test_empty_program(self):
        """Собрать исходник из пустых строк и комментариев в пустой файл."""
        self.write_source("# комментарий\n\n")
        result = self.assemble(self.source, "--test-mode")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "Ассемблировано команд: 0")
        self.assertEqual(self.output.read_bytes(), b"")

    def test_output_same_as_source(self):
        """Отклонить общий путь для исходника и выходного файла."""
        source_text = "acc = 857\n"
        self.write_source(source_text)
        self.output = self.source
        result = self.assemble(self.source)
        self.assertEqual(result.returncode, 2)
        self.assertIn("совпадают", result.stderr)
        self.assertEqual(self.source.read_text(encoding="utf-8"), source_text)

    def test_output_is_directory(self):
        """Обработать ошибку записи и удалить временный файл."""
        self.output.mkdir()
        result = self.assemble(SPECIFICATION, "--test-mode")
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)
        self.assertEqual(list(self.output.parent.iterdir()), [self.output])

    def test_out_of_range_operands(self):
        """Отклонить отрицательные числа и переполнение обоих форматов."""
        cases = (
            ("acc = -1", "8388607"),
            ("acc = 8388608", "8388607"),
            ("mem[65536] = acc", "65535"),
            ("acc = acc % mem[-1]", "65535"),
        )
        for command, maximum in cases:
            with self.subTest(command=command):
                self.write_source(command)
                result = self.assemble(self.source)
                self.assertEqual(result.returncode, 2)
                message = f"Строка 1: поле B должно быть от 0 до {maximum}"
                self.assertIn(message, result.stderr)

    def test_input_path_with_spaces_and_utf8_bom(self):
        """Прочитать файл Windows с BOM и пробелами в пути."""
        self.source.write_text("acc = 857\n", encoding="utf-8-sig")
        result = self.assemble(self.source, "--test-mode")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.output.read_bytes(), bytes.fromhex("50 D6 00 00"))

    def test_missing_source(self):
        """Обработать отсутствующий файл средствами CLI."""
        result = self.assemble(self.source)
        self.assertEqual(result.returncode, 2)
        self.assertIn(self.source.name, result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_invalid_encoding(self):
        """Сообщить об ошибке кодировки без трассировки Python."""
        self.source.write_bytes(b"\xff")
        result = self.assemble(self.source)
        self.assertEqual(result.returncode, 2)
        self.assertIn("UTF-8", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_required_cli_options(self):
        """Проверить обязательность путей к исходнику и результату."""
        result = self.invoke()
        self.assertEqual(result.returncode, 2)
        self.assertIn("--input", result.stderr)
        self.assertIn("--output", result.stderr)


if __name__ == "__main__":
    unittest.main()

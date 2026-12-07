"""Проверки интерпретатора через его командную строку."""

import os
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as element_tree
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COPY_ARRAY = ROOT / "tests" / "fixtures" / "copy_array.asm"
REMAINDER = ROOT / "tests" / "fixtures" / "remainder.asm"


class InterpreterTests(unittest.TestCase):
    """Выполнение команд, общая память и ошибки входных данных."""

    def setUp(self):
        """Подготовить временные файлы для сборки и запуска."""
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.source = Path(directory.name) / "program.asm"
        self.binary = Path(directory.name) / "machine code.bin"
        self.dump = Path(directory.name) / "memory dump.xml"

    def invoke(self, script, *args):
        """Запустить выбранную программу и сохранить оба потока вывода."""
        return subprocess.run(
            [sys.executable, str(ROOT / "src" / script), *args],
            capture_output=True,
            encoding="utf-8",
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
            check=False,
        )

    def assemble(self, source):
        """Собрать исходник штатным ассемблером."""
        result = self.invoke(
            "main.py", "--input", str(source), "--output", str(self.binary)
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def interpret(self, addresses):
        """Запустить интерпретатор для запрошенного диапазона."""
        return self.invoke(
            "interpreter.py", "--input", str(self.binary), "--output",
            str(self.dump), "--range", addresses,
        )

    def read_memory(self):
        """Прочитать пары адресов и значений из XML в исходном порядке."""
        root = element_tree.parse(self.dump).getroot()
        return [(int(cell.attrib["address"]), int(cell.text)) for cell in root]

    def test_copy_array(self):
        """Сверить исходный и скопированный массивы в XML-дампе."""
        self.assemble(COPY_ARRAY)
        self.dump.write_text("old dump", encoding="utf-8")
        result = self.interpret("100:107")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Дамп памяти 100:107", result.stdout)
        root = element_tree.parse(self.dump).getroot()
        self.assertEqual(root.tag, "memory")
        self.assertEqual(root.attrib, {"start": "100", "end": "107"})
        self.assertTrue(all(cell.tag == "cell" for cell in root))
        values = [17, 256, 4096, 0] * 2
        self.assertEqual(self.read_memory(), list(zip(range(100, 108), values)))

    def test_remainder_values_in_memory(self):
        """Сверить остатки от деления после записи в память."""
        self.assemble(REMAINDER)
        result = self.interpret("200:204")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = list(zip(range(200, 205), [2, 0, 4, 0, 4095]))
        self.assertEqual(self.read_memory(), expected)

    def test_zero_divisor_preserves_existing_dump(self):
        """Сообщить о нулевом делителе и сохранить прежний XML-дамп."""
        self.source.write_text(
            "acc = 17\nmem[200] = acc\nacc = acc % mem[150]\n",
            encoding="utf-8",
        )
        self.assemble(self.source)
        self.dump.write_bytes(b"previous result")
        result = self.interpret("200:200")
        self.assertEqual(result.returncode, 2)
        self.assertIn("Деление на ноль в команде по адресу 7", result.stderr)
        self.assertIn("В ячейке 150 хранится 0", result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(self.dump.read_bytes(), b"previous result")

    def test_write_changes_bytes_of_a_future_instruction(self):
        """Записать в общую память и выполнить изменённую команду."""
        self.source.write_text(
            "acc = 1\nmem[8] = acc\nacc = 0\nmem[100] = acc\n",
            encoding="utf-8",
        )
        self.assemble(self.source)
        result = self.interpret("100:100")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_memory(), [(100, 4)])

    def test_last_memory_address(self):
        """Хранить и читать целое 23-битное значение по адресу 65535."""
        self.source.write_text(
            "acc = 8388607\nmem[65535] = acc\nacc = 65535\n"
            "acc = mem[acc]\nmem[65534] = acc\n",
            encoding="utf-8",
        )
        self.assemble(self.source)
        result = self.interpret("65534:65535")
        self.assertEqual(result.returncode, 0, result.stderr)
        expected = [(65534, 8388607), (65535, 8388607)]
        self.assertEqual(self.read_memory(), expected)

    def test_invalid_memory_address(self):
        """Отклонить чтение через аккумулятор за пределами памяти."""
        self.source.write_text(
            "acc = 65536\nacc = mem[acc]\n", encoding="utf-8"
        )
        self.assemble(self.source)
        result = self.interpret("0:0")
        self.assertEqual(result.returncode, 2)
        self.assertIn("адрес чтения 65536 вне памяти", result.stderr)
        self.assertFalse(self.dump.exists())

    def test_empty_program(self):
        """Для пустой программы сохранить нулевые значения памяти."""
        self.binary.write_bytes(b"")
        result = self.interpret("0:1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.read_memory(), [(0, 0), (1, 0)])

    def test_oversized_program_is_rejected(self):
        """Отклонить программу, которая не помещается в память."""
        self.binary.write_bytes(b"\x13" * 65537)
        result = self.interpret("0:1")
        self.assertEqual(result.returncode, 2)
        self.assertIn("превышает 65536 байт", result.stderr)
        self.assertFalse(self.dump.exists())

    def test_malformed_commands_preserve_dump(self):
        """Сообщить причину ошибки и сохранить существующий дамп."""
        self.dump.write_bytes(b"previous result")
        cases = (
            ("00", "неизвестный код операции"),
            ("10 00", "команда обрезана"),
            ("53", "резервные биты"),
        )
        for binary, message in cases:
            with self.subTest(binary=binary):
                self.binary.write_bytes(bytes.fromhex(binary))
                result = self.interpret("0:0")
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)
                self.assertEqual(self.dump.read_bytes(), b"previous result")

    def test_output_same_as_input(self):
        """Защитить двоичную программу от перезаписи дампом."""
        program = b"\x13"
        self.binary.write_bytes(program)
        self.dump = self.binary
        result = self.interpret("0:0")
        self.assertEqual(result.returncode, 2)
        self.assertIn("совпадают", result.stderr)
        self.assertEqual(self.binary.read_bytes(), program)

    def test_invalid_ranges(self):
        """Отклонить неверный синтаксис и выход за границы памяти."""
        self.binary.write_bytes(b"")
        for addresses in ("1", "2:1", "0:65536", "x:5", "-1:0"):
            with self.subTest(addresses=addresses):
                result = self.interpret(addresses)
                self.assertEqual(result.returncode, 2)
                self.assertIn("--range", result.stderr)
                self.assertFalse(self.dump.exists())


if __name__ == "__main__":
    unittest.main()

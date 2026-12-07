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

    def test_elementwise_remainder_for_three_programs(self):
        """Сверить два входных вектора и новый вектор из девяти остатков."""
        cases = (
            (
                [17, 23, 42, 19, 64, 88, 91, 100, 123],
                [5, 7, 10, 3, 9, 12, 11, 30, 17],
                [2, 2, 2, 1, 1, 4, 3, 10, 4],
            ),
            (
                [0, 5, 12, 4, 0, 9, 16, 1, 8],
                [7, 5, 4, 9, 1, 1, 20, 2, 8],
                [0, 0, 0, 4, 0, 0, 16, 1, 0],
            ),
            (
                [
                    8388607, 8000000, 65536, 65535, 4097, 4096,
                    1048576, 1048577, 8388606,
                ],
                [4096, 1000003, 257, 256, 1024, 4096, 65535, 524288, 8388607],
                [4095, 999979, 1, 255, 1, 0, 16, 1, 8388606],
            ),
        )
        for number, (left, right, remainder) in enumerate(cases, start=1):
            with self.subTest(example=number):
                source = COPY_ARRAY.parent / f"vector_remainder_{number}.asm"
                self.assemble(source)
                result = self.interpret("300:326")
                self.assertEqual(result.returncode, 0, result.stderr)
                expected = list(zip(range(300, 327), left + right + remainder))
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

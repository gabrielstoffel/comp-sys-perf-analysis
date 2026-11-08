"""Tests for reading OR-Library Set Covering files (feature 001, task T2).

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pipeline.instances.orlib_scp_to_mps import InstanceFormatError, SetCoverInstance, read_orlib

RAW = Path(__file__).resolve().parents[3] / "data" / "raw" / "orlib"

# 3 rows, 4 columns. Row 1 is covered by columns 1 and 2, row 2 by 2 and 3, row 3 by 4.
TINY = """3 4
 5 1 2 7
 2 1 2
 2 2 3
 1 4
"""


class ReadOrlibTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(tempfile.mkdtemp())

    def write(self, text: str, name: str = "case.txt") -> Path:
        path = self.directory / name
        path.write_bytes(text.encode("latin-1"))
        return path

    def assertRejected(self, text: str, *fragments: str) -> None:
        with self.assertRaises(InstanceFormatError) as raised:
            read_orlib(self.write(text))
        message = str(raised.exception)
        self.assertIn("case.txt", message)
        for fragment in fragments:
            self.assertIn(fragment, message)

    def test_tiny_instance(self):
        instance = read_orlib(self.write(TINY, "tiny.txt"))
        self.assertEqual(instance, SetCoverInstance(name="tiny", costs=(5, 1, 2, 7), rows=((1, 2), (2, 3), (4,))))
        self.assertEqual((instance.row_count, instance.column_count, instance.nonzeros), (3, 4, 5))

    def test_line_breaks_carry_no_meaning(self):
        one_line = read_orlib(self.write(" ".join(TINY.split()), "tiny.txt"))
        self.assertEqual(one_line, read_orlib(self.write(TINY, "tiny.txt")))

    def test_study_instances(self):
        # Dimensions from the files' headers; nonzeros counted on 2026-11-05 (etapa2/02-instancias.md).
        expected = {"scp41": (200, 1000, 4009), "scpa1": (300, 3000, 18091), "scpb1": (300, 3000, 44921),
                    "scpc1": (400, 4000, 32041), "scpnre1": (500, 5000, 249448)}
        for name, (rows, columns, nonzeros) in expected.items():
            with self.subTest(instance=name):
                instance = read_orlib(RAW / f"{name}.txt")
                self.assertEqual(instance.name, name)
                self.assertEqual((instance.row_count, instance.column_count, instance.nonzeros),
                                 (rows, columns, nonzeros))
                self.assertEqual((min(instance.costs), max(instance.costs)), (1, 100))

    def test_file_ends_early(self):
        self.assertRejected("3 4\n 5 1 2 7\n 2 1 2\n", "file ends before", "row 2")

    def test_data_after_the_last_row(self):
        self.assertRejected(TINY + " 9\n", "line 6", "unexpected data", "'9'")

    def test_column_outside_range(self):
        self.assertRejected("1 2\n 1 1\n 1 3\n", "line 3", "row 1", "column 3", "1..2")

    def test_repeated_column(self):
        self.assertRejected("1 2\n 1 1\n 2 1 1\n", "line 3", "column 1 more than once")

    def test_uncovered_row(self):
        self.assertRejected("1 2\n 1 1\n 0\n", "line 3", "row 1 is not covered")

    def test_not_an_integer(self):
        self.assertRejected("1 2\n 1 x\n 1 1\n", "line 2", "cost of column 2", "'x'")

    def test_integer_forms_python_accepts_but_the_format_does_not(self):
        for token in ["1_0", "+5", "1.0", "0x1"]:
            with self.subTest(token=token):
                self.assertRejected(f"1 2\n 1 {token}\n 1 1\n", "line 2")

    def test_non_positive_dimensions(self):
        for header in ["0 2", "2 0", "-1 2"]:
            with self.subTest(header=header):
                self.assertRejected(f"{header}\n 1 1\n", "line 1", "must be positive")

    def test_empty_file(self):
        self.assertRejected("", "file ends before the number of rows")

    def test_non_ascii_file(self):
        self.assertRejected("1 1\n 1\n 1 1 é\n", "not an ASCII file")


if __name__ == "__main__":
    unittest.main()

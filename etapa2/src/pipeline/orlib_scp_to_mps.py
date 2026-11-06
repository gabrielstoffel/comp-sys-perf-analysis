"""OR-Library Set Covering instances: reading and validation (MPS writing: task T3).

Set Covering: choose columns (subsets) of minimum total cost so that every row
(element) is covered by at least one chosen column.

    minimize    sum_j c_j x_j
    subject to  sum_j a_ij x_j >= 1   for every row i
                x_j in {0, 1}

OR-Library file format (https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html):
a stream of whitespace-separated integers, with line breaks carrying no meaning.

    m n                     number of rows, number of columns
    c_1 ... c_n             cost of each column
    for each row i = 1..m:  k_i, then the k_i columns (1-based) that cover row i

Design: etapa2/features/001-instances-pipeline.md, section 7.2.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path


INTEGER = re.compile(r"-?[0-9]+")  # plain decimal; rejects forms int() accepts, such as "1_000" or "+5"


class InstanceFormatError(ValueError):
    """The file does not follow the OR-Library Set Covering format."""


@dataclass(frozen=True)
class SetCoverInstance:
    name: str
    costs: tuple[int, ...]             # costs[j - 1] is the cost of column j
    rows: tuple[tuple[int, ...], ...]  # rows[i - 1] lists the columns covering row i

    @property
    def row_count(self) -> int:
        return len(self.rows)

    @property
    def column_count(self) -> int:
        return len(self.costs)

    @property
    def nonzeros(self) -> int:
        return sum(len(columns) for columns in self.rows)


def read_orlib(path: Path) -> SetCoverInstance:
    """Read and validate one OR-Library Set Covering file.

    Raises InstanceFormatError naming the file, the line and what was expected.
    """
    numbers = _NumberStream(path)

    row_count = numbers.take("the number of rows")
    column_count = numbers.take("the number of columns")
    if row_count <= 0 or column_count <= 0:
        raise numbers.error(f"the number of rows and columns must be positive, got {row_count} and {column_count}")

    costs = tuple(numbers.take(f"the cost of column {j}") for j in range(1, column_count + 1))
    rows = tuple(_read_row(numbers, i, column_count) for i in range(1, row_count + 1))

    numbers.expect_end()
    return SetCoverInstance(name=path.stem, costs=costs, rows=rows)


def _read_row(numbers: _NumberStream, row: int, column_count: int) -> tuple[int, ...]:
    count = numbers.take(f"the number of columns covering row {row}")
    if count <= 0:
        raise numbers.error(f"row {row} is not covered by any column")
    columns = tuple(numbers.take(f"column {k} of {count} covering row {row}") for k in range(1, count + 1))
    outside = [column for column in columns if not 1 <= column <= column_count]
    if outside:
        raise numbers.error(f"row {row} refers to column {outside[0]}, outside 1..{column_count}")
    if len(set(columns)) != len(columns):
        repeated = next(column for column in columns if columns.count(column) > 1)
        raise numbers.error(f"row {row} lists column {repeated} more than once")
    return columns


class _NumberStream:
    """The integers of a file, in order, remembering the line of the last one read."""

    def __init__(self, path: Path):
        self.name = path.name
        try:
            text = path.read_text(encoding="ascii")
        except UnicodeDecodeError as error:
            raise InstanceFormatError(f"{self.name}: not an ASCII file ({error.reason} at byte {error.start})") from None
        self._tokens = _tokens_with_lines(text)
        self.line = 0

    def take(self, what: str) -> int:
        try:
            self.line, token = next(self._tokens)
        except StopIteration:
            raise InstanceFormatError(f"{self.name}: file ends before {what}") from None
        if not INTEGER.fullmatch(token):
            raise self.error(f"expected {what}, found {token!r}")
        return int(token)

    def expect_end(self) -> None:
        leftover = next(self._tokens, None)
        if leftover is not None:
            self.line, token = leftover
            raise self.error(f"unexpected data after the last row: {token!r}")

    def error(self, message: str) -> InstanceFormatError:
        return InstanceFormatError(f"{self.name}, line {self.line}: {message}")


def _tokens_with_lines(text: str) -> Iterator[tuple[int, str]]:
    for line_number, line in enumerate(text.splitlines(), start=1):
        for token in line.split():
            yield line_number, token

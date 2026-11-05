#!/usr/bin/env python3
"""Convert an OR-Library standard Set Covering file to free-format MPS."""

from __future__ import annotations

import argparse
from pathlib import Path


def parse_instance(path: Path) -> tuple[list[int], list[list[int]]]:
    tokens = path.read_text(encoding="ascii").split()
    values = iter(tokens)
    try:
        rows = int(next(values))
        columns = int(next(values))
        if rows <= 0 or columns <= 0:
            raise ValueError("row and column counts must be positive")
        costs = [int(next(values)) for _ in range(columns)]
        row_columns: list[list[int]] = []
        for row in range(rows):
            count = int(next(values))
            covered = [int(next(values)) for _ in range(count)]
            if count <= 0:
                raise ValueError(f"row {row + 1} is not covered by any column")
            if any(column < 1 or column > columns for column in covered):
                raise ValueError(f"row {row + 1} contains an out-of-range column")
            if len(set(covered)) != len(covered):
                raise ValueError(f"row {row + 1} repeats a column")
            row_columns.append(covered)
        try:
            extra = next(values)
        except StopIteration:
            return costs, row_columns
        raise ValueError(f"unexpected trailing token: {extra}")
    except StopIteration as exc:
        raise ValueError("file ended before all declared data was read") from exc
    except ValueError as exc:
        if str(exc).startswith(("row ", "unexpected", "file ended", "row and column")):
            raise
        raise ValueError(f"invalid integer or malformed input: {exc}") from exc


def convert(source: Path, destination: Path) -> None:
    costs, row_columns = parse_instance(source)
    columns = len(costs)
    row_count = len(row_columns)
    column_rows: list[list[int]] = [[] for _ in range(columns)]
    for row_index, covered_columns in enumerate(row_columns, start=1):
        for column in covered_columns:
            column_rows[column - 1].append(row_index)

    lines = [
        f"NAME          {source.stem.upper()}",
        "ROWS",
        " N  OBJ",
    ]
    lines.extend(f" G  R{row:06d}" for row in range(1, row_count + 1))
    lines.append("COLUMNS")
    for col_index, cost in enumerate(costs, start=1):
        name = f"X{col_index:06d}"
        covered_rows = column_rows[col_index - 1]
        pairs = [("OBJ", cost)] + [(f"R{row:06d}", 1) for row in covered_rows]
        for pair_index in range(0, len(pairs), 2):
            left = pairs[pair_index]
            fields = [name, left[0], str(left[1])]
            if pair_index + 1 < len(pairs):
                right = pairs[pair_index + 1]
                fields.extend((right[0], str(right[1])))
            lines.append("    " + " ".join(fields))
    lines.append("RHS")
    for row in range(1, row_count + 1):
        lines.append(f" RHS1 R{row:06d} 1")
    lines.append("BOUNDS")
    for col_index in range(1, columns + 1):
        lines.append(f" BV BND1 X{col_index:06d}")
    lines.append("ENDATA")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines) + "\n", encoding="ascii")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    convert(args.source, args.destination)
    print(f"Converted {args.source} -> {args.destination}")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Convert OR-Library Set Covering instances to free-format MPS.

Set Covering: choose columns (subsets) of minimum total cost so that every row
(element) is covered by at least one chosen column.

    minimize    sum_j c_j x_j
    subject to  sum_j a_ij x_j >= 1   for every row i
                x_j in {0, 1}

OR-Library file format (https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html),
a stream of whitespace-separated integers:

    m n                     number of rows, number of columns
    c_1 ... c_n             cost of each column
    for each row i = 1..m:  k_i, then the k_i columns (1-based) that cover row i

MPS mapping: row i is constraint ``R<i>`` (``>= 1``), column j is binary
variable ``X<j>`` with objective coefficient c_j and coefficient 1 in each row
it covers. Names are zero-padded to six digits. The output is deterministic:
the same input always gives the same bytes.

Two commands:

    orlib_scp_to_mps.py convert SOURCE.txt DEST.mps
    orlib_scp_to_mps.py build --raw-dir data/raw/orlib --out DIR

``build`` is what the Nix package ``.#instances`` runs: it verifies every raw
file against ``SHA256SUMS`` in the raw directory, converts each one, and writes
the MPS files, their ``SHA256SUMS`` and ``instances.json``.

Design: etapa2/features/001-instances-pipeline.md.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from dataclasses import dataclass
from pathlib import Path

from event_log import EventLog

OBJECTIVE_ROW = "OBJ"
MANIFEST_FORMAT_VERSION = 1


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


# --- reading -----------------------------------------------------------------

def read_orlib(path: Path) -> SetCoverInstance:
    """Read and validate one OR-Library Set Covering file."""
    numbers = _integers(path)

    def take(what: str) -> int:
        try:
            return next(numbers)
        except StopIteration:
            raise InstanceFormatError(f"{path.name}: file ended while reading {what}") from None

    row_count, column_count = take("the row count"), take("the column count")
    if row_count <= 0 or column_count <= 0:
        raise InstanceFormatError(f"{path.name}: row and column counts must be positive")

    costs = tuple(take(f"the cost of column {j}") for j in range(1, column_count + 1))

    rows = []
    for i in range(1, row_count + 1):
        count = take(f"the column count of row {i}")
        columns = tuple(take(f"column {k} of row {i}") for k in range(1, count + 1))
        _check_row(path, i, columns, column_count)
        rows.append(columns)

    leftover = next(numbers, None)
    if leftover is not None:
        raise InstanceFormatError(f"{path.name}: unexpected data after the last row ({leftover})")
    return SetCoverInstance(name=path.stem, costs=costs, rows=tuple(rows))


def _integers(path: Path):
    for token in path.read_text(encoding="ascii").split():
        try:
            yield int(token)
        except ValueError:
            raise InstanceFormatError(f"{path.name}: not an integer: {token!r}") from None


def _check_row(path: Path, row: int, columns: tuple[int, ...], column_count: int) -> None:
    if not columns:
        raise InstanceFormatError(f"{path.name}: row {row} is not covered by any column")
    if any(not 1 <= column <= column_count for column in columns):
        raise InstanceFormatError(f"{path.name}: row {row} refers to a column outside 1..{column_count}")
    if len(set(columns)) != len(columns):
        raise InstanceFormatError(f"{path.name}: row {row} lists a column twice")


# --- writing -----------------------------------------------------------------

def row_name(i: int) -> str:
    return f"R{i:06d}"


def column_name(j: int) -> str:
    return f"X{j:06d}"


def rows_of_each_column(instance: SetCoverInstance) -> list[list[int]]:
    """Transpose the row-wise cover lists: result[j - 1] lists the rows column j covers."""
    covered: list[list[int]] = [[] for _ in range(instance.column_count)]
    for i, columns in enumerate(instance.rows, start=1):
        for j in columns:
            covered[j - 1].append(i)
    return covered


def to_mps(instance: SetCoverInstance) -> str:
    """Free-format MPS text of the Set Covering model (see module docstring)."""
    lines = [f"NAME          {instance.name.upper()}", "ROWS", f" N  {OBJECTIVE_ROW}"]
    lines += [f" G  {row_name(i)}" for i in range(1, instance.row_count + 1)]

    lines.append("COLUMNS")
    for j, (cost, rows) in enumerate(zip(instance.costs, rows_of_each_column(instance)), start=1):
        entries = [(OBJECTIVE_ROW, cost)] + [(row_name(i), 1) for i in rows]
        # Two (row, value) entries per line, the usual MPS layout.
        for first in range(0, len(entries), 2):
            pair = entries[first:first + 2]
            fields = [column_name(j)] + [str(part) for entry in pair for part in entry]
            lines.append("    " + " ".join(fields))

    lines.append("RHS")
    lines += [f" RHS1 {row_name(i)} 1" for i in range(1, instance.row_count + 1)]
    lines.append("BOUNDS")
    lines += [f" BV BND1 {column_name(j)}" for j in range(1, instance.column_count + 1)]
    lines.append("ENDATA")
    return "\n".join(lines) + "\n"


# --- checksums ---------------------------------------------------------------

def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_checksums(path: Path) -> dict[str, str]:
    """Parse ``sha256sum`` output into {file name: hash}; directories are dropped."""
    checksums = {}
    for number, line in enumerate(path.read_text(encoding="ascii").splitlines(), start=1):
        if not line.strip():
            continue
        digest, _, name = line.partition("  ")
        if len(digest) != 64 or not name:
            raise InstanceFormatError(f"{path}: line {number} is not '<sha256>  <file>'")
        checksums[Path(name).name] = digest
    return checksums


# --- commands ----------------------------------------------------------------

def convert(source: Path, destination: Path, events: EventLog) -> dict[str, object]:
    """Convert one file and return its manifest entry."""
    with events.step("convert_instance", instance=source.stem, source=source.name) as result:
        raw = source.read_bytes()
        instance = read_orlib(source)
        mps = to_mps(instance).encode("ascii")
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(mps)
        entry = {
            "name": instance.name,
            "source_file": source.name,
            "source_sha256": sha256_bytes(raw),
            "rows": instance.row_count,
            "columns": instance.column_count,
            "nonzeros": instance.nonzeros,
            "density": round(instance.nonzeros / (instance.row_count * instance.column_count), 6),
            "cost_min": min(instance.costs),
            "cost_max": max(instance.costs),
            "mps_file": destination.name,
            "mps_sha256": sha256_bytes(mps),
        }
        result.update(rows=entry["rows"], columns=entry["columns"], mps_sha256=entry["mps_sha256"])
    return entry


def build(raw_dir: Path, out_dir: Path, events: EventLog) -> list[dict[str, object]]:
    """Verify every raw file listed in SHA256SUMS, convert it, and write the outputs."""
    with events.step("build_instances", raw_dir=raw_dir, out_dir=out_dir) as result:
        expected = read_checksums(raw_dir / "SHA256SUMS")
        if not expected:
            raise InstanceFormatError(f"{raw_dir}/SHA256SUMS lists no files")
        entries = []
        for name in sorted(expected):
            source = raw_dir / name
            actual = sha256_bytes(source.read_bytes())
            if actual != expected[name]:
                events.emit("raw_file.mismatch", file=name, expected_sha256=expected[name], actual_sha256=actual)
                raise InstanceFormatError(f"{name}: SHA-256 {actual} differs from SHA256SUMS ({expected[name]})")
            events.emit("raw_file.verified", file=name, sha256=actual)
            entries.append(convert(source, out_dir / f"{source.stem}.mps", events))

        out_dir.mkdir(parents=True, exist_ok=True)
        sums = "".join(f"{entry['mps_sha256']}  {entry['mps_file']}\n" for entry in entries)
        (out_dir / "SHA256SUMS").write_text(sums, encoding="ascii")
        manifest = {
            "format_version": MANIFEST_FORMAT_VERSION,
            "converter": "scripts/orlib_scp_to_mps.py",
            "converter_sha256": sha256_bytes(Path(__file__).read_bytes()),
            "instances": entries,
        }
        (out_dir / "instances.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="ascii")
        result.update(instances=[entry["name"] for entry in entries])
    return entries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Convert OR-Library Set Covering files to MPS.")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("convert", help="convert one file")
    one.add_argument("source", type=Path)
    one.add_argument("destination", type=Path)
    many = commands.add_parser("build", help="verify and convert every file listed in RAW_DIR/SHA256SUMS")
    many.add_argument("--raw-dir", type=Path, required=True)
    many.add_argument("--out", type=Path, required=True)
    many.add_argument("--no-timestamps", action="store_true", help="omit data.timestamp from events")
    args = parser.parse_args(argv)

    events = EventLog(timestamps=not getattr(args, "no_timestamps", False))
    try:
        if args.command == "convert":
            convert(args.source, args.destination, events)
        else:
            build(args.raw_dir, args.out, events)
    except (InstanceFormatError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

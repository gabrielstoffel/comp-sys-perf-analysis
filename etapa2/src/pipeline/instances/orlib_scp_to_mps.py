"""Convert OR-Library Set Covering instances to free-format MPS.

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

MPS model: row i is the constraint ``R<i> >= 1``; column j is the binary variable
``X<j>`` with objective coefficient c_j and coefficient 1 in every row it
covers. Names are zero-padded to six digits. The output depends only on the
file's name and content, so the same input always gives the same bytes.

Commands (run from etapa2/src):

    python3 -m pipeline.instances.orlib_scp_to_mps convert SOURCE.txt DEST.mps
    python3 -m pipeline.instances.orlib_scp_to_mps build --raw-dir DIR --out OUT

``build`` checks every file listed in ``DIR/SHA256SUMS`` against its hash, then
converts each one and writes ``OUT/<name>.mps``, ``OUT/SHA256SUMS`` and
``OUT/instances.json``. Log lines (pipeline.logger) go to stderr.

Design: etapa2/features/001-instances-pipeline.md, sections 7.2 and 7.3.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

from pipeline.logger import Logger


INTEGER = re.compile(r"-?[0-9]+")  # plain decimal; rejects forms int() accepts, such as "1_000" or "+5"


class InstanceFormatError(ValueError):
    """The file does not follow the OR-Library Set Covering format."""


class RawDataError(RuntimeError):
    """The raw files do not match SHA256SUMS, or SHA256SUMS is malformed."""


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


# --- writing MPS -------------------------------------------------------------

OBJECTIVE_ROW = "OBJ"


def row_name(i: int) -> str:
    return f"R{i:06d}"


def column_name(j: int) -> str:
    return f"X{j:06d}"


def rows_of_each_column(instance: SetCoverInstance) -> list[list[int]]:
    """Transpose the cover lists: result[j - 1] lists, in increasing order, the rows column j covers."""
    covered: list[list[int]] = [[] for _ in range(instance.column_count)]
    for i, columns in enumerate(instance.rows, start=1):
        for j in columns:
            covered[j - 1].append(i)
    return covered


def to_mps(instance: SetCoverInstance) -> str:
    """Free-format MPS text of the instance's Set Covering model."""
    lines = [f"NAME          {instance.name.upper()}", "ROWS", f" N  {OBJECTIVE_ROW}"]
    lines += [f" G  {row_name(i)}" for i in range(1, instance.row_count + 1)]

    lines.append("COLUMNS")
    for j, (cost, rows) in enumerate(zip(instance.costs, rows_of_each_column(instance)), start=1):
        entries = [(OBJECTIVE_ROW, cost)] + [(row_name(i), 1) for i in rows]
        for first in range(0, len(entries), 2):  # two (row, value) entries per line
            fields = [column_name(j)] + [str(part) for entry in entries[first:first + 2] for part in entry]
            lines.append("    " + " ".join(fields))

    lines.append("RHS")
    lines += [f" RHS1 {row_name(i)} 1" for i in range(1, instance.row_count + 1)]
    lines.append("BOUNDS")
    lines += [f" BV BND1 {column_name(j)}" for j in range(1, instance.column_count + 1)]
    lines.append("ENDATA")
    return "\n".join(lines) + "\n"


# --- checksums ---------------------------------------------------------------

CHECKSUM_LINE = re.compile(r"(?P<digest>[0-9a-f]{64}) [ *](?P<path>.+)")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_checksums(path: Path) -> dict[str, str]:
    """{file name: SHA-256} from a file in ``sha256sum`` format; directories in paths are dropped."""
    checksums: dict[str, str] = {}
    for number, line in enumerate(path.read_text(encoding="ascii").splitlines(), start=1):
        if not line.strip():
            continue
        match = CHECKSUM_LINE.fullmatch(line)
        if match is None:
            raise RawDataError(f"{path.name}, line {number}: expected '<sha256>  <file>', found {line!r}")
        name = Path(match["path"]).name
        if name in checksums:
            raise RawDataError(f"{path.name}, line {number}: {name} is listed twice")
        checksums[name] = match["digest"]
    if not checksums:
        raise RawDataError(f"{path.name} lists no files")
    return checksums


# --- commands ----------------------------------------------------------------

MANIFEST_FORMAT_VERSION = 1
CONVERTER = "etapa2/src/pipeline/orlib_scp_to_mps.py"


def convert(source: Path, destination: Path, log: Logger) -> dict[str, object]:
    """Convert one file; return its entry for instances.json."""
    log.info("convert_instance.started", instance=source.stem, source=source.name)
    try:
        instance = read_orlib(source)
        mps = to_mps(instance).encode("ascii")
        destination.write_bytes(mps)
        entry = {
            "name": instance.name,
            "source_file": source.name,
            "source_sha256": sha256_hex(source.read_bytes()),
            "rows": instance.row_count,
            "columns": instance.column_count,
            "nonzeros": instance.nonzeros,
            "density": round(instance.nonzeros / (instance.row_count * instance.column_count), 6),
            "cost_min": min(instance.costs),
            "cost_max": max(instance.costs),
            "mps_file": destination.name,
            "mps_sha256": sha256_hex(mps),
        }
    except Exception as error:  # noqa: BLE001 - log then re-raise
        log.error("convert_instance.failed", instance=source.stem, error=str(error))
        raise
    log.info("convert_instance.finished", instance=source.stem,
             rows=instance.row_count, columns=instance.column_count, mps_sha256=entry["mps_sha256"])
    return entry


def verify_raw_files(raw_dir: Path, log: Logger) -> list[Path]:
    """Check every file listed in raw_dir/SHA256SUMS; return them sorted by name."""
    expected = read_checksums(raw_dir / "SHA256SUMS")
    verified = []
    for name in sorted(expected):
        path = raw_dir / name
        if not path.is_file():
            raise RawDataError(f"{name} is listed in SHA256SUMS but missing from {raw_dir}")
        actual = sha256_hex(path.read_bytes())
        if actual != expected[name]:
            log.error("raw_file.mismatch", file=name, expected_sha256=expected[name], actual_sha256=actual)
            raise RawDataError(f"{name}: SHA-256 is {actual}, SHA256SUMS says {expected[name]}")
        log.info("raw_file.verified", file=name, sha256=actual)
        verified.append(path)
    return verified


def build(raw_dir: Path, out_dir: Path, log: Logger) -> list[dict[str, object]]:
    """Verify all raw files first, then convert each one and write the instance set.

    Nothing is written if any raw file fails its check. ``out_dir`` must not
    exist or be empty, so no file from an earlier build can be mixed in.
    """
    log.info("build_instances.started", raw_dir=raw_dir, out_dir=out_dir)
    try:
        if out_dir.exists() and any(out_dir.iterdir()):
            raise RawDataError(f"{out_dir} is not empty")
        sources = verify_raw_files(raw_dir, log)
        out_dir.mkdir(parents=True, exist_ok=True)
        entries = [convert(source, out_dir / f"{source.stem}.mps", log) for source in sources]

        sums = "".join(f"{entry['mps_sha256']}  {entry['mps_file']}\n" for entry in entries)
        (out_dir / "SHA256SUMS").write_text(sums, encoding="ascii")
        manifest = {
            "format_version": MANIFEST_FORMAT_VERSION,
            "converter": CONVERTER,
            "converter_sha256": sha256_hex(Path(__file__).read_bytes()),
            "instances": entries,
        }
        (out_dir / "instances.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="ascii")
    except Exception as error:  # noqa: BLE001 - log then re-raise
        log.error("build_instances.failed", raw_dir=raw_dir, out_dir=out_dir, error=str(error))
        raise
    log.info("build_instances.finished", instances=[entry["name"] for entry in entries])
    return entries


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m pipeline.instances.orlib_scp_to_mps",
                                     description="Convert OR-Library Set Covering files to MPS.")
    parser.add_argument("--no-timestamps", action="store_true", help="omit data.timestamp from log lines")
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("convert", help="convert one file")
    one.add_argument("source", type=Path)
    one.add_argument("destination", type=Path)
    many = commands.add_parser("build", help="verify and convert every file listed in RAW_DIR/SHA256SUMS")
    many.add_argument("--raw-dir", type=Path, required=True)
    many.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)

    log = Logger(sys.stderr, timestamps=not args.no_timestamps)
    try:
        if args.command == "convert":
            convert(args.source, args.destination, log)
        else:
            build(args.raw_dir, args.out, log)
    except (InstanceFormatError, RawDataError, OSError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

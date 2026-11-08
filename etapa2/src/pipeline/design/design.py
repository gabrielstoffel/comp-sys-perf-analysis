"""Read and validate the experimental design the harness runs.

The design is a CSV, one row per planned run (feature 003, section 7.10). It is
the authority on what and how to measure: the factors (solver, version,
instance), repetitions, seeds, time limits, and the already-randomised order.
The harness does not choose any of these; it reads this file and runs the rows
in the file's order.

This module only reads and validates. Running the rows is the harness.

    design = load_design(Path("designs/pilot.csv"), catalog, instance_names, log=log)
    for row in design.rows:          # ascending order
        ...run row...

A design is refused before anything is built (R9b) when the header is wrong, a
``build_attr`` is not in the catalogue or disagrees with it, an ``instance`` is
unknown, a ``run_id`` or ``order`` repeats, ``order`` is not increasing, or a
seed is present for GLPK / missing for CBC and HiGHS. Each rejection logs
``design.invalid`` and raises DesignError.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from pipeline.logger import Logger, NullLogger
from pipeline.solvers.solvers import SolverTarget

# The CSV header, in order. The file must match it exactly.
COLUMNS = (
    "run_id", "order", "solver", "version", "build_attr",
    "instance", "repetition", "solver_seed", "time_limit_seconds",
)

# GLPK's branch-and-cut has no seed, so its rows leave solver_seed empty.
SOLVERS_WITHOUT_SEED = ("GLPK",)


class DesignError(RuntimeError):
    """The design is malformed, or inconsistent with the catalogue or instances."""


@dataclass(frozen=True)
class DesignRow:
    """One planned run; the fields are the CSV columns."""

    run_id: str
    order: int
    solver: str
    version: str
    build_attr: str
    instance: str
    repetition: int
    solver_seed: int | None          # None for GLPK
    time_limit_seconds: int


@dataclass(frozen=True)
class Design:
    """A validated design: its rows in execution order and the file they came from."""

    path: Path
    rows: tuple[DesignRow, ...]

    @property
    def run_ids(self) -> list[str]:
        return [row.run_id for row in self.rows]

    def summary(self) -> dict[str, object]:
        """A glance at the campaign, for the log and the record."""
        return {
            "cells": len(self.rows),
            "solvers": sorted({row.solver for row in self.rows}),
            "versions": sorted({f"{row.solver} {row.version}" for row in self.rows}),
            "instances": sorted({row.instance for row in self.rows}),
            "max_repetition": max((row.repetition for row in self.rows), default=0),
        }


def parse_design(text: str, log: Logger | None = None) -> list[DesignRow]:
    """Parse the CSV into rows, in the file's order.

    Checks the header and each row's shape, not the catalogue or instances;
    that is validate(). A malformed file logs design.invalid and raises.
    """
    log = log or NullLogger()

    def reject(message: str) -> DesignError:
        log.error("design.invalid", reason=message)
        return DesignError(message)

    reader = csv.DictReader(text.splitlines())

    if reader.fieldnames is None:
        raise reject("the design has no header row")

    header = [name.strip() for name in reader.fieldnames]
    if header != list(COLUMNS):
        raise reject(f"the header must be exactly {list(COLUMNS)}, but it is {header}")

    rows: list[DesignRow] = []
    for line_number, record in enumerate(reader, start=2):   # the header is line 1
        try:
            rows.append(_row_from_record(record))
        except DesignError as error:
            raise reject(str(error)) from None

    if not rows:
        raise reject("the design has a header but no rows")

    return rows


def validate(
    rows: Iterable[DesignRow],
    catalog: dict[str, SolverTarget],
    instances: Iterable[str],
    log: Logger | None = None,
) -> list[DesignRow]:
    """Return the rows sorted by order, or raise if the design is inconsistent.

    Every run must name a build in the catalogue whose solver and version it
    reports correctly, and an instance that exists. run_id and order must not
    repeat. The first problem logs design.invalid and raises DesignError.
    """
    log = log or NullLogger()
    rows = list(rows)
    known_instances = set(instances)

    def reject(message: str) -> DesignError:
        log.error("design.invalid", reason=message)
        return DesignError(message)

    seen_run_ids: set[str] = set()
    seen_orders: set[int] = set()

    for row in rows:
        if row.run_id in seen_run_ids:
            raise reject(f"run_id {row.run_id!r} appears more than once")
        seen_run_ids.add(row.run_id)

        if row.order in seen_orders:
            raise reject(f"{row.run_id}: order {row.order} is already used by another run")
        seen_orders.add(row.order)

        # The build must exist and the row must describe it correctly, so the
        # CSV cannot claim a build is a different solver or version than it is.
        target = catalog.get(row.build_attr)
        if target is None:
            raise reject(f"{row.run_id}: build_attr {row.build_attr!r} is not in the catalogue")
        if row.solver != target.solver:
            raise reject(f"{row.run_id}: says {row.solver!r} but {row.build_attr} is {target.solver!r}")
        if row.version != target.version:
            raise reject(f"{row.run_id}: says version {row.version!r} but {row.build_attr} is {target.version!r}")

        if row.instance not in known_instances:
            raise reject(f"{row.run_id}: instance {row.instance!r} is not in the instance set")

    ordered = sorted(rows, key=lambda row: row.order)
    return ordered


def load_design(
    path: Path,
    catalog: dict[str, SolverTarget],
    instances: Iterable[str],
    log: Logger | None = None,
) -> Design:
    """Read, parse and validate a design file.

    instances are the valid instance names (the keys of read_expected(), say).
    Logs design.loaded with a summary of the campaign on success, or
    design.invalid on any failure.
    """
    log = log or NullLogger()

    try:
        text = path.read_text(encoding="utf-8")
    except OSError as error:
        log.error("design.invalid", reason=f"cannot read {path}: {error}")
        raise DesignError(f"cannot read the design {path}: {error}") from None

    rows = parse_design(text, log=log)
    ordered = validate(rows, catalog, instances, log=log)
    design = Design(path=path, rows=tuple(ordered))

    log.info("design.loaded", path=path, **design.summary())
    return design


# --- turning one CSV record into a typed row ---------------------------------


def _row_from_record(record: dict[str, str]) -> DesignRow:
    run_id = _text(record, "run_id")
    if not run_id:
        raise DesignError("a row has an empty run_id")

    solver = _text(record, "solver")

    return DesignRow(
        run_id=run_id,
        order=_count(record, "order", run_id),
        solver=solver,
        version=_text(record, "version"),
        build_attr=_text(record, "build_attr"),
        instance=_text(record, "instance"),
        repetition=_count(record, "repetition", run_id),
        solver_seed=_seed(solver, _text(record, "solver_seed"), run_id),
        time_limit_seconds=_count(record, "time_limit_seconds", run_id),
    )


def _text(record: dict[str, str], field: str) -> str:
    return (record.get(field) or "").strip()


def _count(record: dict[str, str], field: str, run_id: str) -> int:
    """A required positive whole number (order, repetition, time limit)."""
    value = _text(record, field)
    try:
        number = int(value)
    except ValueError:
        raise DesignError(f"{run_id}: {field} must be a whole number, not {value!r}") from None

    if number <= 0:
        raise DesignError(f"{run_id}: {field} must be greater than zero, not {number}")

    return number


def _seed(solver: str, value: str, run_id: str) -> int | None:
    """GLPK leaves the seed empty; CBC and HiGHS need an integer seed."""
    if solver in SOLVERS_WITHOUT_SEED:
        if value:
            raise DesignError(f"{run_id}: {solver} takes no seed, but solver_seed is {value!r}")
        return None

    if not value:
        raise DesignError(f"{run_id}: {solver} needs a solver_seed")

    try:
        return int(value)
    except ValueError:
        raise DesignError(f"{run_id}: solver_seed must be a whole number, not {value!r}") from None

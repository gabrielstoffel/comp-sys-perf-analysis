"""Extract run outcomes from solver logs/solution files and verify Set Covering solutions.

Design (see specs/features/001-harness-metrics.md and 002-solution-verification.md):

* Status and objective come from the machine-readable solution file each solver
  writes (GLPK ``-w``, CBC ``-solution``, HiGHS ``--solution_file``). Log text
  is used for the termination reason, dual bound, nodes and solver time, which
  are not in the solution files.
* The gap is recomputed by the harness with one formula for every solver,
  ``100 * (primal - dual) / max(|primal|, 1e-10)`` for minimisation, because
  each solver defines and rounds its own gap differently. The solver-printed
  gap is kept as ``solver_gap_raw``.
* ``nodes`` is solver-specific and must only be compared across versions of the
  same solver: GLPK reports subproblems removed from the tree (second number of
  its ``(active; removed)`` progress pair), CBC "Enumerated nodes", HiGHS "Nodes".
"""

from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

NUMBER = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
COLUMN_NAME = re.compile(r"^X(\d{6})$")


@dataclass
class Outcome:
    status: str = "unclassified"   # optimal | feasible_limit | timeout_no_solution | infeasible | unclassified
    objective: float | None = None
    dual_bound: float | None = None
    gap_percent: float | None = None
    solver_gap_raw: str = ""
    nodes: int | None = None
    solver_time_seconds: float | None = None
    columns: dict[int, float] = field(default_factory=dict)  # 1-based column -> value
    notes: list[str] = field(default_factory=list)

    def as_row(self) -> dict[str, object]:
        row = asdict(self)
        row.pop("columns")
        row["notes"] = "; ".join(self.notes)
        return row


def _last(pattern: str, text: str, flags: int = 0) -> re.Match[str] | None:
    matches = list(re.finditer(pattern, text, flags))
    return matches[-1] if matches else None


def _float(value: str | None) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) else None


def _column_index(name: str) -> int | None:
    match = COLUMN_NAME.match(name)
    return int(match.group(1)) if match else None


def harness_gap(primal: float | None, dual: float | None) -> float | None:
    if primal is None or dual is None:
        return None
    return 100.0 * (primal - dual) / max(abs(primal), 1e-10)


# --------------------------------------------------------------------------- GLPK

def parse_glpk(log: str, solution: Path) -> Outcome:
    out = Outcome()
    stat = None
    if solution.is_file():
        for line in solution.read_text(encoding="utf-8", errors="replace").splitlines():
            parts = line.split()
            if not parts:
                continue
            if parts[0] == "s" and len(parts) >= 6 and parts[1] == "mip":
                stat = parts[4]  # o optimal, f feasible, n no feasible, u undefined
                out.objective = _float(parts[5]) if stat in {"o", "f"} else None
            elif parts[0] == "j" and len(parts) >= 3:
                out.columns[int(parts[1])] = float(parts[2])
    else:
        out.notes.append("solution file missing")
    time_limit = "TIME LIMIT EXCEEDED" in log
    if stat == "o":
        out.status = "optimal"
    elif stat == "f":
        out.status = "feasible_limit" if time_limit else "unclassified"
    elif stat == "n" or "PROBLEM HAS NO INTEGER FEASIBLE SOLUTION" in log:
        out.status = "infeasible"
    elif stat == "u" and time_limit:
        out.status = "timeout_no_solution"

    progress = [line for line in log.splitlines() if re.match(r"^\+\s*\d+:", line)]
    if progress:
        last = progress[-1]
        bound = re.search(rf">=\s+({NUMBER}|tree is empty|-inf)", last)
        if bound and bound.group(1) not in {"tree is empty", "-inf"}:
            out.dual_bound = _float(bound.group(1))
        gap = re.search(r"(\d+\.\d)%", last)
        out.solver_gap_raw = gap.group(1) + "%" if gap else ""
        pair = re.search(r"\((\d+); (\d+)\)\s*$", last)
        if pair:
            out.nodes = int(pair.group(2))
    if out.status == "optimal" and out.dual_bound is None:
        out.dual_bound = out.objective  # "tree is empty": bound proved equal to the incumbent
    used = _last(rf"Time used:\s+({NUMBER}) secs", log)
    out.solver_time_seconds = _float(used.group(1)) if used else None
    out.gap_percent = harness_gap(out.objective, out.dual_bound)
    return out


# --------------------------------------------------------------------------- CBC

def parse_cbc(log: str, solution: Path) -> Outcome:
    out = Outcome()
    header = ""
    if solution.is_file():
        lines = solution.read_text(encoding="utf-8", errors="replace").splitlines()
        header = lines[0].strip() if lines else ""
        for line in lines[1:]:
            parts = line.split()
            # "<index> <name> <value> <reduced cost>"; optional leading "**" marks infeasibility
            if parts and parts[0] == "**":
                parts = parts[1:]
                out.notes.append("CBC flagged an infeasible entry in the solution file")
            if len(parts) >= 3:
                column = _column_index(parts[1])
                if column is not None:
                    out.columns[column] = float(parts[2])
    else:
        out.notes.append("solution file missing")
    value = re.search(rf"objective value\s+({NUMBER})", header)
    low = header.lower()
    if low.startswith("optimal"):
        out.status = "optimal"
    elif low.startswith("stopped on time"):
        out.status = "timeout_no_solution" if "no integer solution" in low else "feasible_limit"
    elif "infeasible" in low:
        out.status = "infeasible"
    if out.status in {"optimal", "feasible_limit"} and value:
        out.objective = _float(value.group(1))

    lower = _last(rf"^Lower bound:\s+({NUMBER})", log, re.MULTILINE)
    out.dual_bound = _float(lower.group(1)) if lower else None
    if out.status == "optimal" and out.dual_bound is None:
        out.dual_bound = out.objective  # CBC omits "Lower bound" when optimality is proved
    gap = _last(rf"^Gap:\s+({NUMBER})", log, re.MULTILINE)
    out.solver_gap_raw = gap.group(1) if gap else ""
    nodes = _last(r"^Enumerated nodes:\s+(\d+)", log, re.MULTILINE)
    out.nodes = int(nodes.group(1)) if nodes else None
    wall = _last(rf"^Time \(Wallclock seconds\):\s+({NUMBER})", log, re.MULTILINE)
    out.solver_time_seconds = _float(wall.group(1)) if wall else None
    out.gap_percent = harness_gap(out.objective, out.dual_bound)
    return out


# --------------------------------------------------------------------------- HiGHS

def parse_highs(log: str, solution: Path) -> Outcome:
    out = Outcome()
    model_status = ""
    primal_status = ""
    if solution.is_file():
        lines = solution.read_text(encoding="utf-8", errors="replace").splitlines()
        section = None
        for index, line in enumerate(lines):
            if line == "Model status" and index + 1 < len(lines):
                model_status = lines[index + 1].strip()
            elif line == "# Primal solution values" and index + 1 < len(lines):
                primal_status = lines[index + 1].strip()
            elif line.startswith("Objective ") and primal_status == "Feasible" and out.objective is None:
                out.objective = _float(line.split()[1])
            if line.startswith("#"):
                section = "columns" if line.startswith("# Columns") else None
                continue
            if section == "columns":
                parts = line.split()
                if len(parts) == 2:
                    column = _column_index(parts[0])
                    if column is not None:
                        out.columns[column] = float(parts[1])
    else:
        out.notes.append("solution file missing")
    status = model_status.lower()
    if status == "optimal":
        out.status = "optimal"
    elif status == "time limit reached":
        out.status = "feasible_limit" if primal_status == "Feasible" else "timeout_no_solution"
    elif status == "infeasible":
        out.status = "infeasible"
    if out.status == "timeout_no_solution":
        out.objective = None

    report = log.split("Solving report", 1)[1] if "Solving report" in log else ""
    dual = re.search(rf"^\s*Dual bound\s+({NUMBER}|-?inf)", report, re.MULTILINE)
    out.dual_bound = _float(dual.group(1)) if dual else None
    gap = re.search(r"^\s*Gap\s+(\S+)", report, re.MULTILINE)
    out.solver_gap_raw = gap.group(1) if gap else ""
    nodes = re.search(r"^\s*Nodes\s+(\d+)", report, re.MULTILINE)
    out.nodes = int(nodes.group(1)) if nodes else None
    timing = re.search(rf"^\s*Timing\s+({NUMBER})", report, re.MULTILINE)
    out.solver_time_seconds = _float(timing.group(1)) if timing else None
    if not report:
        out.notes.append("HiGHS solving report not found in log")
    out.gap_percent = harness_gap(out.objective, out.dual_bound)
    return out


PARSERS = {"GLPK": parse_glpk, "CBC": parse_cbc, "HiGHS": parse_highs}


def parse(solver: str, log: str, solution: Path) -> Outcome:
    return PARSERS[solver](log, solution)


# --------------------------------------------------------------------------- verification

def verify_cover(costs: list[int], rows: list[list[int]], columns: dict[int, float],
                 objective: float | None, tolerance: float = 1e-6) -> tuple[str, int | None]:
    """Check a reported solution against the original OR-Library instance.

    Returns (check, recomputed_cost). check is one of:
    ``ok``, ``no_solution``, ``non_integral``, ``uncovered_rows:<n>``,
    ``cost_mismatch``, ``bad_column_index``.
    """
    if objective is None:
        return "no_solution", None
    selected: set[int] = set()
    for column, value in columns.items():
        if not 1 <= column <= len(costs):
            return "bad_column_index", None
        if abs(value - round(value)) > tolerance:
            return "non_integral", None
        if round(value) == 1:
            selected.add(column)
    cost = sum(costs[column - 1] for column in selected)
    uncovered = sum(1 for covered in rows if not selected.intersection(covered))
    if uncovered:
        return f"uncovered_rows:{uncovered}", cost
    if abs(cost - objective) > 1e-6 * max(1.0, abs(objective)):
        return "cost_mismatch", cost
    return "ok", cost

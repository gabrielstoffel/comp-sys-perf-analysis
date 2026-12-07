#!/usr/bin/env python3
"""Read each solver's raw output into one tidy analysis table.

The harness keeps the raw output of every run and does not interpret it:
runs.csv has only the objective measurements (time, CPU, RSS, exit). To
answer the study's question — which version proves the optimum, and when — we
have to read, from each run, what the solver answered: did it prove optimal? what
objective? what dual bound / gap at the time limit?

That answer lives in the solver's solution file (and, for the dual bound and gap,
in its log), and each solver writes it differently. This module reads the raw
artefacts (never editing them) and produces a new tidy table, one row per run,
with the status, objective and gap added. Doing this in code — not by reading
files and typing numbers — keeps the result reproducible: it processes the data
programmatically, avoids manual manipulation, and always links back to the raw
data.

Formats, all confirmed against the pilot of 2026-11-06 and stable across the
studied versions:

* GLPK (--write): a machine-readable ``s mip <rows> <cols> <o|f|n> <obj>`` line,
  where o = proved optimal, f = feasible without proof, n = no solution.
  GLPK 4.57 writes an older raw format with the same option: a ``<rows> <cols>``
  header, then ``<status code> <objective>`` (5 = optimal, 2 = feasible, 1 and 4 =
  no solution), then the row and column values. Found in campaign 3, block 1, where
  every 4.57 run came out as ``error`` although its log said INTEGER OPTIMAL.
* CBC (-solution): the first line is ``Optimal - objective value <x>`` or
  ``Stopped on time - objective value <x>``.
* HiGHS (--solution_file): a ``Model status`` block (Optimal / Time limit
  reached / Infeasible) and an ``Objective <x>`` in the primal-solution section.

The dual bound, the solver's own gap text and the node count come from the log
and differ per solver, so they are kept raw and labelled; a single recomputed gap
uses one formula for all three (recomputed_gap).
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from pipeline.logger import Logger, NullLogger
from pipeline.harness.run_harness import RESULT_COLUMNS as RUNS_COLUMNS

ROOT = Path(__file__).resolve().parents[4]

# The tidy table's columns: every runs.csv column, then the parsed result, then
# the campaign each row came from (so a row traces back to its raw/<run_id>/).
PARSED_COLUMNS = (
    "status", "objective", "dual_bound", "gap_recomputed", "solver_gap_raw",
    "nodes", "result_evidence",
)
TIDY_COLUMNS = RUNS_COLUMNS + PARSED_COLUMNS + ("source_run",)

# One normalised status per run.
STATUS_OPTIMAL = "optimal"                      # solver proved optimality
STATUS_FEASIBLE_LIMIT = "feasible_limit"        # incumbent, stopped at a limit, no proof
STATUS_TIMEOUT_NO_SOLUTION = "timeout_no_solution"
STATUS_INFEASIBLE = "infeasible"
STATUS_ERROR = "error"                          # run/read/parse failure

KNOWN_SOLVERS = ("GLPK", "CBC", "HiGHS")


@dataclass(frozen=True)
class SolverResult:
    """What one run answered, read from its raw output.

    ``objective`` is the incumbent from the solution file. ``dual_bound`` comes
    from the log and is present only when there is no proof (on a proof the dual
    equals the objective). ``nodes`` is solver-specific, so compare it only
    within one solver. ``evidence`` is the line that decided the status, kept so
    a reader can audit the call.
    """

    status: str
    objective: float | None
    dual_bound: float | None
    solver_gap_raw: str | None
    nodes: int | None
    evidence: str


def read_result(solver: str, solution_text: str, log_text: str,
                log: Logger | None = None) -> SolverResult:
    """Interpret the raw output of one run. Pure: it takes the texts, not paths.

    Dispatches to the solver's reader. An unknown solver, or output with no
    recognisable status, becomes STATUS_ERROR with the evidence recorded — a bad
    run is never dropped silently.
    """
    log = log or NullLogger()

    if solver == "GLPK":
        result = _read_glpk(solution_text, log_text)
    elif solver == "CBC":
        result = _read_cbc(solution_text, log_text)
    elif solver == "HiGHS":
        result = _read_highs(solution_text, log_text)
    else:
        log.error("result.invalid", solver=solver, reason="unknown solver")
        return SolverResult(STATUS_ERROR, None, None, None, None,
                            evidence=f"unknown solver {solver!r}")

    log.info("result.read", solver=solver, status=result.status,
             objective=result.objective)
    return result


# --- GLPK --------------------------------------------------------------------

# The solution's status line: "s mip <rows> <cols> <o|f|n> <objective>".
_GLPK_SMIP = re.compile(r"^s mip \d+ \d+ ([ofn]) (\S+)", re.MULTILINE)
# A progress line in the log: "mip = <incumbent> >= <dual> <gap>%". The last one
# holds the final incumbent and dual bound.
_GLPK_PROGRESS = re.compile(r"mip =\s*([-\d.eE+]+)\s*>=\s*([-\d.eE+]+)")


# GLPK 4.57's older raw solution format: "<rows> <cols>" on the first line and
# "<status code> <objective>" on the second. Status codes are the library's
# glp_get_mip_status values: 1 undefined, 2 feasible, 3 infeasible, 4 no feasible
# solution, 5 optimal, 6 unbounded.
_GLPK_RAW = re.compile(r"\A\s*(\d+)\s+(\d+)[ \t]*\r?\n[ \t]*([1-6])\s+(\S+)")
_GLPK_RAW_STATUS = {"5": "o", "2": "f", "1": "n", "4": "n"}


def _read_glpk(solution_text: str, log_text: str) -> SolverResult:
    match = _GLPK_SMIP.search(solution_text)
    if match is None:
        return _read_glpk_raw(solution_text, log_text)

    code = match.group(1)
    objective = float(match.group(2))

    if code == "o":
        status = STATUS_OPTIMAL
    elif code == "f":
        status = STATUS_FEASIBLE_LIMIT
    else:
        # 'n': the solution file has a status line but no solution.
        return SolverResult(STATUS_TIMEOUT_NO_SOLUTION, None, None, None, None,
                            evidence=match.group(0))

    # The dual bound is only meaningful without a proof; read the last one logged.
    dual = None
    if status == STATUS_FEASIBLE_LIMIT:
        progress = _GLPK_PROGRESS.findall(log_text)
        if progress:
            dual = float(progress[-1][1])

    return SolverResult(status, objective, dual, None, None, evidence=match.group(0))


def _read_glpk_raw(solution_text: str, log_text: str) -> SolverResult:
    """The older raw format of GLPK 4.57; anything else stays an error with its evidence."""
    raw = _GLPK_RAW.match(solution_text)
    code = _GLPK_RAW_STATUS.get(raw.group(3)) if raw else None
    if raw is None or code is None:
        return SolverResult(STATUS_ERROR, None, None, None, None,
                            evidence="no 's mip' line in GLPK solution")

    evidence = f"raw mip {raw.group(1)} {raw.group(2)} status {raw.group(3)} {raw.group(4)}"
    if code == "n":
        return SolverResult(STATUS_TIMEOUT_NO_SOLUTION, None, None, None, None, evidence=evidence)
    try:
        objective = float(raw.group(4))
    except ValueError:
        return SolverResult(STATUS_ERROR, None, None, None, None,
                            evidence=f"unreadable objective in GLPK raw solution: {raw.group(4)!r}")

    dual = None
    if code == "f":
        progress = _GLPK_PROGRESS.findall(log_text)
        if progress:
            dual = float(progress[-1][1])
    status = STATUS_OPTIMAL if code == "o" else STATUS_FEASIBLE_LIMIT
    return SolverResult(status, objective, dual, None, None, evidence=evidence)


# --- CBC ---------------------------------------------------------------------

# The log reports the LP-relaxation bound as "best possible <x>" (not rounded),
# and the node count as "After <n> nodes".
_CBC_BEST_POSSIBLE = re.compile(r"best possible\s+([-\d.]+)")
_CBC_NODES = re.compile(r"After (\d+) nodes")
_CBC_OBJECTIVE = re.compile(r"objective value\s+([-\d.eE+]+)")


def _read_cbc(solution_text: str, log_text: str) -> SolverResult:
    first_line = solution_text.splitlines()[0] if solution_text.strip() else ""
    head = first_line.lower()

    if head.startswith("optimal"):
        status = STATUS_OPTIMAL
    elif head.startswith("stopped on time"):
        status = STATUS_FEASIBLE_LIMIT       # has an incumbent, stopped at the limit
    elif "infeasible" in head:
        return SolverResult(STATUS_INFEASIBLE, None, None, None, None,
                            evidence=first_line)
    else:
        return SolverResult(STATUS_ERROR, None, None, None, None,
                            evidence=first_line or "empty CBC solution")

    objective = _float_or_none(_CBC_OBJECTIVE, first_line)

    dual = None
    if status == STATUS_FEASIBLE_LIMIT:
        best = _CBC_BEST_POSSIBLE.findall(log_text)
        if best:
            dual = float(best[-1])

    nodes = _last_int(_CBC_NODES, log_text)
    return SolverResult(status, objective, dual, None, nodes, evidence=first_line)


# --- HiGHS -------------------------------------------------------------------

# The solution: "Model status\n<status>" then "Objective <x>" in the primal block.
_HIGHS_STATUS = re.compile(r"Model status\s*\n\s*(.+)")
_HIGHS_OBJECTIVE = re.compile(r"^Objective\s+([-\d.eE+]+)", re.MULTILINE)
# The log's Solving report: dual bound, the solver's own gap text, node count.
_HIGHS_DUAL = re.compile(r"Dual bound\s+([-\d.eE+]+)")
_HIGHS_GAP = re.compile(r"Gap\s+([\d.]+%)")
_HIGHS_NODES = re.compile(r"^\s*Nodes\s+(\d+)", re.MULTILINE)


def _read_highs(solution_text: str, log_text: str) -> SolverResult:
    # HiGHS writes its status in the solution file; normalise it for comparison.
    status_match = _HIGHS_STATUS.search(solution_text)
    if status_match is None:
        model_status = ""
    else:
        model_status = status_match.group(1).strip().lower()
    objective = _float_or_none(_HIGHS_OBJECTIVE, solution_text)

    if model_status == "optimal":
        status = STATUS_OPTIMAL
    elif "time limit" in model_status:
        # With an incumbent it is feasible-no-proof; without one it is no solution.
        if objective is None:
            status = STATUS_TIMEOUT_NO_SOLUTION
        else:
            status = STATUS_FEASIBLE_LIMIT
    elif "infeasible" in model_status:
        return SolverResult(STATUS_INFEASIBLE, None, None, None, None,
                            evidence=f"HiGHS model status {model_status!r}")
    else:
        return SolverResult(STATUS_ERROR, objective, None, None, None,
                            evidence=f"HiGHS model status {model_status!r}")

    # The dual bound is meaningful only without a proof (on a proof it equals the
    # objective); read it from the log when we stopped at the limit.
    dual = None
    gap_raw = None
    if status == STATUS_FEASIBLE_LIMIT:
        dual = _float_or_none(_HIGHS_DUAL, log_text)
        gap_raw = _first_group(_HIGHS_GAP, log_text)

    nodes = _last_int(_HIGHS_NODES, log_text)
    return SolverResult(status, objective, dual, gap_raw, nodes,
                        evidence=f"Model status: {model_status}")


# --- the common recomputed gap -----------------------------------------------


def recomputed_gap(objective: float | None, dual_bound: float | None) -> float | None:
    """A relative gap with one formula for all solvers: (incumbent - dual) /
    |incumbent|, for minimisation. None when either value is missing.

    The costs are integers, but we do NOT round the dual here: each solver's raw
    dual is kept and the same formula is applied. A rounding rule (ceil(dual) for
    integer costs), if used, belongs in the analysis and is documented there, not
    hidden in the parser.
    """
    if objective is None or dual_bound is None or objective == 0:
        return None
    return (objective - dual_bound) / abs(objective)


# --- small parsing helpers ---------------------------------------------------


def _float_or_none(pattern: re.Pattern, text: str) -> float | None:
    match = pattern.search(text)
    if match is None:
        return None
    return float(match.group(1))


def _first_group(pattern: re.Pattern, text: str) -> str | None:
    match = pattern.search(text)
    if match is None:
        return None
    return match.group(1)


def _last_int(pattern: re.Pattern, text: str) -> int | None:
    found = pattern.findall(text)
    if not found:
        return None
    return int(found[-1])


# --- assembling the tidy table from a campaign's raw records -----------------


def collect(run_dir: Path, log: Logger | None = None) -> list[dict[str, object]]:
    """Read a campaign's runs.csv and, for each run, read its raw output and
    parse the result into one tidy row.

    Does not change anything under run_dir; it only reads. A run whose raw output
    is missing or unreadable becomes STATUS_ERROR, never dropped silently.
    """
    log = log or NullLogger()
    campaign = run_dir.name

    rows = []
    for base in _read_runs_csv(run_dir / "runs.csv"):
        raw = run_dir / "raw" / base["run_id"]
        solution_text = _read_text(raw / "solution")
        # HiGHS writes to stdout and/or HiGHS.log; read both so the dual/gap are
        # found wherever the version put them.
        log_text = _read_text(raw / "stdout.txt") + "\n" + _read_text(raw / "HiGHS.log")

        result = read_result(base["solver"], solution_text, log_text, log=log)
        rows.append(_merge(base, result, campaign))

    log.info("results.collected", run_dir=str(run_dir), rows=len(rows))
    return rows


def write_processed(run_dirs: list[Path], out_path: Path,
                    log: Logger | None = None) -> int:
    """Collect one or more campaigns into a single tidy table at out_path.

    Each row records its source campaign, so every row traces back to a raw
    record. Returns the number of rows written.
    """
    log = log or NullLogger()

    all_rows = []
    for run_dir in run_dirs:
        all_rows.extend(collect(run_dir, log=log))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(TIDY_COLUMNS))
        writer.writeheader()
        for row in all_rows:
            writer.writerow(row)

    log.info("results.written", path=str(out_path), rows=len(all_rows),
             campaigns=[d.name for d in run_dirs])
    return len(all_rows)


def _cell(value: object) -> object:
    """A value for a CSV cell, writing a missing value (None) as an empty cell."""
    if value is None:
        return ""
    return value


def _merge(base: dict[str, str], result: SolverResult, campaign: str) -> dict[str, object]:
    """One tidy row: the runs.csv columns, the parsed result, the source campaign."""
    gap = recomputed_gap(result.objective, result.dual_bound)
    if gap is None:
        gap_cell = ""
    else:
        gap_cell = round(gap, 6)

    row = dict(base)
    row["status"] = result.status
    row["objective"] = _cell(result.objective)
    row["dual_bound"] = _cell(result.dual_bound)
    row["gap_recomputed"] = gap_cell
    row["solver_gap_raw"] = _cell(result.solver_gap_raw)
    row["nodes"] = _cell(result.nodes)
    row["result_evidence"] = result.evidence
    row["source_run"] = campaign
    return row


def _read_runs_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _read_text(path: Path) -> str:
    """The file's text, or empty when it is absent (a missing raw artefact must
    not crash the parser; it becomes an error row instead)."""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


# --- CLI ---------------------------------------------------------------------


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--runs", required=True,
                        help="comma-separated campaign directories (data/runs/harness-...)")
    parser.add_argument("--out", type=Path, required=True,
                        help="output table, e.g. data/processed/pilot/results.csv")
    args = parser.parse_args(argv)

    log = Logger(sys.stderr)
    run_dirs = [_absolute(Path(part.strip())) for part in args.runs.split(",") if part.strip()]
    if not run_dirs:
        parser.error("no campaign directories given")

    count = write_processed(run_dirs, _absolute(args.out), log=log)
    print(f"wrote {count} rows to {args.out}")
    return 0


def _absolute(path: Path) -> Path:
    if path.is_absolute():
        return path
    return Path.cwd() / path


if __name__ == "__main__":
    raise SystemExit(main())

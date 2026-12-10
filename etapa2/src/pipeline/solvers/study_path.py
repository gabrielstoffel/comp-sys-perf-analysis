"""Check that a solver build works along the path the study measures.

STATUS: written but NOT wired into prepare_solvers and NOT covered by tests yet. Nothing
imports it, so it protects nothing today. The parser fix in results.py (GLPK 4.57 raw
format) is what keeps campaign 3 readable; this check is the planned early warning.

``solvers.probe`` confirms a build solves a trivial model, but it reads the
objective from the solver's LOG and writes the solution with a different option.
The study does neither: the harness runs the command built by
``command.build_command`` and the analysis reads the SOLUTION FILE with
``results.read_result``. A version can pass the probe and still produce a
solution file the analysis cannot read; GLPK 4.57 did exactly that in campaign 3
(its ``-w`` file has an older format), and every one of its runs came out as
``error`` hours later.

This check closes the gap. It runs the study's own command on the probe model and
requires the study's own parser to read an optimal objective of 1 from the file.
Used by ``prepare_solvers``: a build that fails it is not ready, and the failure
shows up in seconds, before any measurement.

    result = study_path_check(target, binary)
    result.ok            # True only if the parser read 'optimal' and objective 1
    result.evidence      # what the parser saw, or why it failed
"""

from __future__ import annotations

import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pipeline.analysis.results import STATUS_OPTIMAL, read_result
from pipeline.logger import Logger, NullLogger
from pipeline.solvers.command import build_command
from pipeline.solvers.solvers import SolverTarget, probe_model_text

PROBE_TIME_LIMIT_SECONDS = 60
PROBE_SEED = 1            # used by CBC and HiGHS; GLPK takes none


@dataclass(frozen=True)
class StudyPathResult:
    ok: bool
    status: str
    objective: float | None
    evidence: str
    exit_code: int


def evaluate_solution(solver: str, solution_text: str, log_text: str) -> StudyPathResult:
    """Apply the study's parser to a probe run's output (pure, testable).

    ``ok`` requires status ``optimal`` and an objective of 1 (the probe model's
    optimum). Anything else, including an unreadable file, is not ok.
    """
    result = read_result(solver, solution_text, log_text)
    objective = result.objective
    ok = (result.status == STATUS_OPTIMAL and objective is not None
          and abs(objective - 1.0) < 1e-6)
    return StudyPathResult(ok=ok, status=result.status, objective=objective,
                           evidence=result.evidence or "", exit_code=0)


def study_path_check(target: SolverTarget, binary: Path, log: Logger | None = None,
                     timeout: float = 120.0) -> StudyPathResult:
    """Run the study's command for ``target`` on the probe model and parse the result."""
    log = log or NullLogger()
    log.info("study_path.started", attr=target.attr)
    seed = None if target.solver == "GLPK" else PROBE_SEED

    with tempfile.TemporaryDirectory(prefix="study-path-") as tmp:
        workdir = Path(tmp)
        model = workdir / "probe.mps"
        model.write_text(probe_model_text(), encoding="ascii")
        command = build_command(target.solver, binary, model, workdir,
                                PROBE_TIME_LIMIT_SECONDS, seed, log=log)
        if command.options_file is not None:
            name, contents = command.options_file
            (workdir / name).write_text(contents, encoding="ascii")

        try:
            run = subprocess.run(command.argv, cwd=workdir, text=True,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                 timeout=timeout, check=False)
            output, exit_code = run.stdout, run.returncode
        except subprocess.TimeoutExpired:
            result = StudyPathResult(False, "timeout", None, "probe run timed out", -1)
            log.error("study_path.finished", attr=target.attr, ok=False, reason="timeout")
            return result

        solution = command.solution_file
        solution_text = solution.read_text(encoding="utf-8", errors="replace") if solution.is_file() else ""
        parsed = evaluate_solution(target.solver, solution_text, output)
        result = StudyPathResult(parsed.ok, parsed.status, parsed.objective,
                                 parsed.evidence or ("no solution file written" if not solution_text else ""),
                                 exit_code)

    log.info("study_path.finished", attr=target.attr, ok=result.ok,
             status=result.status, objective=result.objective)
    return result

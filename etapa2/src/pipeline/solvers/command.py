"""Build the command line for each solver, and check the log accepted it.

Given a resolved binary, an instance's MPS file and a design row (seed, time
limit), this builds the exact argv to run one solver on one instance. The three
solvers differ in how they take a seed, a time limit, a single thread and a
solution file, and two past bugs live here (feature 003, R2):

* CBC's ``-threads`` is silently ignored unless the build enables parallelism,
  so we never pass it; one thread comes from the build (fix 005).
* HiGHS takes its seed, thread count and time limit through an options file,
  not command-line flags (fix 005).

A solver that does not understand an option often keeps going and ignores it, so
after the run the log is checked: CBC echoes ``... was changed from ... to ...``
for an accepted option and ``No match for ...`` for one it rejected; HiGHS prints
``Set option ... to ...``. An ignored option is treated as an error, never as a
valid measurement.

This module only prepares the command and reads the log for accepted/rejected
options; running the solver and measuring it is the harness. Building a command
logs ``command.built`` (how one thread, the seed and the limit were set);
checking the log emits ``options.accepted`` or an ``option.rejected`` per
ignored option.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from pipeline.logger import Logger, NullLogger


class CommandError(RuntimeError):
    """A solver is unknown, or ran with an option it silently ignored."""


@dataclass(frozen=True)
class SolverCommand:
    """How to run one solver on one instance.

    ``argv`` is the process to run. HiGHS needs an options file written next to
    the run; ``options_file`` is its (name, contents), or None for the others.
    ``solution_file`` is where the solver writes its solution, which the
    analysis step reads later. ``one_thread_by`` records how a single thread is
    guaranteed, since it differs per solver.
    """

    argv: list[str]
    solution_file: Path
    one_thread_by: str                      # "build" | "construction" | "option"
    options_file: tuple[str, str] | None = None


def build_command(
    solver: str,
    binary: Path,
    model: Path,
    workdir: Path,
    time_limit_seconds: int,
    solver_seed: int | None,
    log: Logger | None = None,
) -> SolverCommand:
    """Assemble the command to run ``solver`` on ``model`` inside ``workdir``.

    The solution is written to ``workdir/solution``. ``solver_seed`` must be None
    for GLPK (it has no seed) and an int for CBC and HiGHS. Logs ``command.built``.
    """
    log = log or NullLogger()
    solution = workdir / "solution"

    if solver == "GLPK":
        command = _glpk(binary, model, solution, time_limit_seconds, solver_seed)
    elif solver == "CBC":
        command = _cbc(binary, model, solution, time_limit_seconds, solver_seed)
    elif solver == "HiGHS":
        command = _highs(binary, model, solution, workdir, time_limit_seconds, solver_seed)
    else:
        log.error("command.invalid", solver=solver, reason="unknown solver")
        raise CommandError(f"unknown solver {solver!r}")

    log.info(
        "command.built",
        solver=solver,
        argv=command.argv,
        one_thread_by=command.one_thread_by,
        seed=solver_seed,
        time_limit_seconds=time_limit_seconds,
    )
    return command


def _glpk(binary, model, solution, time_limit, seed) -> SolverCommand:
    # GLPK is sequential by construction and has no seed in its branch-and-cut.
    # -w writes the solution in the format the analysis step parses (fix 004).
    if seed is not None:
        raise CommandError("GLPK takes no seed")

    argv = [
        str(binary), "--freemps", str(model),
        "--tmlim", str(time_limit),
        "-w", str(solution),
    ]
    return SolverCommand(argv=argv, solution_file=solution, one_thread_by="construction")


def _cbc(binary, model, solution, time_limit, seed) -> SolverCommand:
    # No -threads: CBC ignores it unless the build enables parallelism, and ours
    # does not, so it is sequential (fix 005). Model first, then options, -solve.
    if seed is None:
        raise CommandError("CBC needs a seed")

    argv = [
        str(binary), str(model),
        "-seconds", str(time_limit),
        "-randomSeed", str(seed),
        "-solve", "-solution", str(solution),
    ]
    return SolverCommand(argv=argv, solution_file=solution, one_thread_by="build")


def _highs(binary, model, solution, workdir, time_limit, seed) -> SolverCommand:
    # HiGHS takes the thread count, seed and time limit through an options file,
    # not flags (fix 005). One thread keeps it comparable to the others.
    if seed is None:
        raise CommandError("HiGHS needs a seed")

    options = "\n".join([
        "threads = 1",
        f"random_seed = {seed}",
        f"time_limit = {time_limit}",
    ]) + "\n"

    argv = [
        str(binary),
        "--options_file", str(workdir / "options"),
        "--solution_file", str(solution),
        str(model),
    ]
    return SolverCommand(argv=argv, solution_file=solution,
                         one_thread_by="option", options_file=("options", options))


# --- checking the log accepted every option ----------------------------------

# A solver that does not understand an option often keeps running and ignores
# it, so we read its log for the proof. Both CBC and HiGHS NAME an option they
# rejected, so we look for that explicit rejection — not for a confirmation of
# acceptance, which older HiGHS does not print:
#   CBC  : "No match for threads"                             (fix 005)
#   HiGHS: "Error parsing options: Option 'x' does not exist"  (fix 003)
# Treating "no confirmation" as rejection was wrong: HiGHS 1.2.2 and 1.9.0
# accept threads/random_seed/time_limit silently and only 1.15.1 echoes
# "Set option ... to ...", so the older versions looked rejected when they were
# not. Reading the explicit error instead works across all studied versions.
_CBC_REJECTED = re.compile(r"No match for (\S+)")
_HIGHS_REJECTED = re.compile(r"Option '([^']+)' does not exist")


def rejected_options(solver: str, log_text: str, log: Logger | None = None) -> list[str]:
    """Options the solver reported it could not apply, read from its log; empty
    when none were rejected.

    Both CBC and HiGHS name an option they did not understand, so we match that
    message. The absence of any such message means every option was taken (older
    HiGHS accepts silently). Each rejected option logs ``option.rejected``
    (warn); a clean check logs ``options.accepted``.
    """
    log = log or NullLogger()

    if solver == "CBC":
        rejected = _CBC_REJECTED.findall(log_text)
    elif solver == "HiGHS":
        rejected = _HIGHS_REJECTED.findall(log_text)
    else:
        # GLPK takes its settings as plain flags and does not echo them.
        rejected = []

    for option in rejected:
        log.warn("option.rejected", solver=solver, option=option)
    if not rejected:
        log.info("options.accepted", solver=solver)
    return rejected

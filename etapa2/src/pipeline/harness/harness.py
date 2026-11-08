"""Run one cell — one verified binary on one instance — under a hard time limit.

A cell is one resolved solver build, one MPS model and one design row. The
executor here runs the solver, holds it to a time limit the solver cannot
silently overrun, and keeps every artefact of the run intact for the analysis
step to read later (feature 003, R3/R4; specs/features/001-harness-metrics.md).

Two things make the measurement trustworthy:

* **GNU time measures the solver, not us.** The solver runs as a child of GNU
  time (the ``.#gnu-time`` package), which writes the peak RSS and the CPU time
  of its own child. Measuring from Python with ``wait4`` would report the RSS
  the harness copied into the solver at ``fork``, not the solver's own
  (specs/features/001-harness-metrics.md).
* **An external watchdog, not the solver's own limit.** The native time limit is
  passed to the solver as well, but it is not a hard stop — the GLPK pilot ran
  past ``--tmlim 60``. So the harness kills the run at ``time_limit + grace``:
  SIGTERM to the process group, then SIGKILL if it does not go. A watchdog kill
  is recorded as data (``termination = external_timeout``), not an error: a CBC
  run with turbo off may legitimately overrun.

Nothing is logged during the timed solve, so logging never perturbs a
measurement: the executor logs ``run_cell.started`` before the process and
``run_cell.finished`` (or ``watchdog.fired``) after it, and emits nothing in
between. Status and objective are not read here; the executor only runs and
measures, and leaves the raw output for the analysis step (D7).
"""

from __future__ import annotations

import os
import signal
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path

from pipeline.solvers.command import SolverCommand
from pipeline.logger import Logger, NullLogger
from pipeline.solvers.solvers import SolverBuild

# GNU time writes these five fields, in this order, to its output file:
# peak RSS (KiB), elapsed wall (s), user CPU (s), system CPU (s), exit status.
GNU_TIME_FORMAT = "%M %e %U %S %x"

# After SIGTERM on a watchdog kill, how long to wait before SIGKILL.
KILL_GRACE_SECONDS = 5.0


@dataclass(frozen=True)
class Measurement:
    """What one run produced, measured from outside the solver.

    Times come from GNU time except ``wall_seconds``, which is the harness's own
    monotonic clock around the process. ``watchdog_fired`` says the run was
    killed at the external limit; ``exit_code`` is the solver's own code (or the
    signal-based code when it was killed), kept for diagnosis, not to classify.
    """

    wall_seconds: float
    cpu_user_seconds: float | None
    cpu_sys_seconds: float | None
    max_rss_kib: int | None
    time_limit_seconds: int
    watchdog_limit_seconds: float
    watchdog_fired: bool
    exit_code: int

    @property
    def termination(self) -> str:
        return "external_timeout" if self.watchdog_fired else "process_exit"


def run_cell(
    build: SolverBuild,
    command: SolverCommand,
    workdir: Path,
    time_limit_seconds: int,
    watchdog_grace: float,
    gnu_time: Path,
    run_id: str,
    log: Logger | None = None,
) -> Measurement:
    """Run ``command`` in ``workdir`` under GNU time and the watchdog, and measure it.

    ``workdir`` must exist; the HiGHS options file (if any) is written into it,
    and the solver's stdout, stderr and GNU time output are captured to files
    there. Returns a Measurement; a watchdog kill is a normal outcome, not an
    error. Logs ``run_cell.started`` and ``run_cell.finished``, plus
    ``watchdog.fired`` if the limit was reached — nothing during the solve.
    """
    log = log or NullLogger()
    watchdog_limit = time_limit_seconds + watchdog_grace

    if command.options_file is not None:
        name, contents = command.options_file
        (workdir / name).write_text(contents, encoding="utf-8")

    time_file = workdir / "gnu-time.txt"
    argv = [str(gnu_time), "-f", GNU_TIME_FORMAT, "-o", str(time_file), *command.argv]

    log.info(
        "run_cell.started",
        run_id=run_id,
        attr=build.target.attr,
        time_limit_seconds=time_limit_seconds,
        watchdog_limit_seconds=watchdog_limit,
    )

    stdout_file = workdir / "stdout.txt"
    stderr_file = workdir / "stderr.txt"
    start = time.monotonic()
    with stdout_file.open("wb") as out, stderr_file.open("wb") as err:
        # Own session so the watchdog can signal the whole group (GNU time and
        # the solver), not just GNU time.
        process = subprocess.Popen(argv, cwd=workdir, stdout=out, stderr=err,
                                   start_new_session=True)
        exit_code, watchdog_fired = _wait_or_kill(process, watchdog_limit)
    wall_seconds = time.monotonic() - start

    measured = _read_gnu_time(time_file)
    result = Measurement(
        wall_seconds=wall_seconds,
        cpu_user_seconds=measured.get("user"),
        cpu_sys_seconds=measured.get("sys"),
        max_rss_kib=measured.get("max_rss_kib"),
        time_limit_seconds=time_limit_seconds,
        watchdog_limit_seconds=watchdog_limit,
        watchdog_fired=watchdog_fired,
        exit_code=exit_code,
    )

    if watchdog_fired:
        log.warn("watchdog.fired", run_id=run_id, limit=time_limit_seconds, grace=watchdog_grace)
    log.info(
        "run_cell.finished",
        run_id=run_id,
        attr=build.target.attr,
        termination=result.termination,
        wall_seconds=round(wall_seconds, 3),
        max_rss_kib=result.max_rss_kib,
        exit_code=exit_code,
    )
    return result


def _wait_or_kill(process: subprocess.Popen, watchdog_limit: float) -> tuple[int, bool]:
    """Wait for the process, or kill its group once the watchdog limit passes.

    Returns the exit code and whether the watchdog fired. On expiry: SIGTERM to
    the group, then SIGKILL if it has not exited within the kill grace.
    """
    try:
        return process.wait(timeout=watchdog_limit), False
    except subprocess.TimeoutExpired:
        pass

    _signal_group(process, signal.SIGTERM)
    try:
        process.wait(timeout=KILL_GRACE_SECONDS)
    except subprocess.TimeoutExpired:
        _signal_group(process, signal.SIGKILL)
        process.wait()
    return process.returncode, True


def _signal_group(process: subprocess.Popen, sig: signal.Signals) -> None:
    """Signal the process's whole group, tolerating a group that already exited."""
    try:
        os.killpg(os.getpgid(process.pid), sig)
    except ProcessLookupError:
        pass


def _read_gnu_time(path: Path) -> dict[str, float | int]:
    """Parse GNU time's output (the GNU_TIME_FORMAT fields), or return {} if the
    file is missing or malformed.

    The file can be absent or partial when the watchdog SIGKILLs the group before
    GNU time flushes it; that is expected on an external timeout, so a missing
    file is not an error here — the measurement simply lacks those fields.
    """
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return {}

    fields = text.split()
    if len(fields) != 5:
        return {}

    try:
        max_rss_kib, elapsed, user, system, _exit = fields
        return {
            "max_rss_kib": int(max_rss_kib),
            "elapsed": float(elapsed),
            "user": float(user),
            "sys": float(system),
        }
    except ValueError:
        return {}

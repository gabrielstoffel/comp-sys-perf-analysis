"""Tests for pipeline.harness (feature 003 T4): the one-cell executor.

These run without a real solver or the real GNU time. A puppet script stands in
for the solver (it can sleep past the limit, print, and choose its exit code),
and a fake GNU time wrapper writes the %M %e %U %S %x output file and then runs
its command — enough to drive the watchdog and the measurement capture.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import sys
import tempfile
import time
import unittest
from datetime import date
from pathlib import Path

from pipeline.solvers.command import SolverCommand, build_command
from pipeline.harness.harness import run_cell, _read_gnu_time
from pipeline.logger import Logger
from pipeline.solvers.solvers import SolverBuild, SolverTarget


def _build(solver="GLPK") -> SolverBuild:
    target = SolverTarget(
        attr="glpk-5_0", solver=solver, version="5.0", release_date=date(2020, 12, 6),
        toolchain="current", nixpkgs="13e53762c5af", compiler="16.2.0",
        executable="puppet", reported_version="5.0", out_path=Path("/nix/store/x-glpk"),
    )
    return SolverBuild(target=target, store_path=Path("/nix/store/x-glpk"),
                       executable=Path("/nix/store/x-glpk/bin/puppet"),
                       banner_version="5.0", compiler_found={})


# A fake GNU time: read its own -f/-o flags the way GNU time does, run the rest,
# and write the five-field output file. The harness calls it exactly as it calls
# the real one.
FAKE_GNU_TIME = """\
import subprocess, sys
args = sys.argv[1:]
out = None
i = 0
while i < len(args):
    if args[i] == "-f":
        i += 2
    elif args[i] == "-o":
        out = args[i + 1]
        i += 2
    else:
        break
code = subprocess.call(args[i:])
with open(out, "w") as f:
    f.write("4936 0.12 0.10 0.02 %d\\n" % code)
sys.exit(code)
"""

# A puppet solver: print a line, sleep SLEEP seconds, exit with CODE.
PUPPET = """\
import sys, time
print("puppet running")
time.sleep(float(sys.argv[1]))
sys.exit(int(sys.argv[2]))
"""


class ReadGnuTimeTests(unittest.TestCase):
    """Parsing %M %e %U %S %x is pure and testable on its own."""

    def _file(self, tmp, text):
        path = Path(tmp) / "gnu-time.txt"
        path.write_text(text, encoding="utf-8")
        return path

    def test_parses_the_five_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            measured = _read_gnu_time(self._file(tmp, "4936 1.23 0.90 0.30 0\n"))
        self.assertEqual(measured["max_rss_kib"], 4936)
        self.assertEqual(measured["user"], 0.90)
        self.assertEqual(measured["sys"], 0.30)
        self.assertEqual(measured["elapsed"], 1.23)

    def test_missing_file_is_empty(self):
        self.assertEqual(_read_gnu_time(Path("/no/such/file")), {})

    def test_partial_file_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(_read_gnu_time(self._file(tmp, "4936 1.23\n")), {})

    def test_non_numeric_file_is_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(_read_gnu_time(self._file(tmp, "a b c d e\n")), {})


class HarnessFixture(unittest.TestCase):
    """A puppet solver and a fake GNU time, both runnable as a plain executable."""

    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        scripts = Path(self._dir.name)
        self.puppet = scripts / "puppet.py"
        self.puppet.write_text(PUPPET, encoding="utf-8")

        fake = scripts / "gnu_time.py"
        fake.write_text(FAKE_GNU_TIME, encoding="utf-8")
        # The real GNU time is one executable; wrap the .py fake in a shim so the
        # harness invokes it the same way.
        self.gnu_time = scripts / "gnu_time"
        self.gnu_time.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{fake}" "$@"\n',
                                 encoding="utf-8")
        self.gnu_time.chmod(0o755)

    def tearDown(self):
        self._dir.cleanup()

    def _puppet_command(self, workdir, sleep, code, options_file=None):
        """A SolverCommand that runs the puppet for `sleep` s, exiting `code`."""
        return SolverCommand(
            argv=[sys.executable, str(self.puppet), str(sleep), str(code)],
            solution_file=workdir / "solution", one_thread_by="construction",
            options_file=options_file)


class RunCellTests(HarnessFixture):
    def test_normal_run_measures_and_captures(self):
        with tempfile.TemporaryDirectory() as work:
            workdir = Path(work)
            command = self._puppet_command(workdir, sleep=0, code=0)
            result = run_cell(_build(), command, workdir, time_limit_seconds=10,
                              watchdog_grace=5, gnu_time=self.gnu_time, run_id="r1")
            self.assertEqual((workdir / "stdout.txt").read_text().strip(), "puppet running")
            self.assertTrue((workdir / "gnu-time.txt").is_file())
        self.assertFalse(result.watchdog_fired)
        self.assertEqual(result.termination, "process_exit")
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(result.max_rss_kib, 4936)
        self.assertGreater(result.wall_seconds, 0)

    def test_watchdog_kills_an_overrunning_run(self):
        with tempfile.TemporaryDirectory() as work:
            workdir = Path(work)
            # Sleeps 30 s, but limit + grace is ~2 s, so the watchdog must kill it.
            command = self._puppet_command(workdir, sleep=30, code=0)
            start = time.monotonic()
            result = run_cell(_build(), command, workdir, time_limit_seconds=1,
                              watchdog_grace=1, gnu_time=self.gnu_time, run_id="r2")
            elapsed = time.monotonic() - start
        self.assertTrue(result.watchdog_fired)
        self.assertEqual(result.termination, "external_timeout")
        self.assertLess(elapsed, 20)   # killed, not waited out

    def test_exit_code_is_recorded(self):
        with tempfile.TemporaryDirectory() as work:
            workdir = Path(work)
            command = self._puppet_command(workdir, sleep=0, code=7)
            result = run_cell(_build(), command, workdir, time_limit_seconds=10,
                              watchdog_grace=5, gnu_time=self.gnu_time, run_id="r3")
        self.assertEqual(result.exit_code, 7)
        self.assertFalse(result.watchdog_fired)

    def test_highs_options_file_is_written(self):
        with tempfile.TemporaryDirectory() as work:
            workdir = Path(work)
            # Take a real HiGHS options file but run the puppet, so the options
            # write is exercised without a real solver.
            built = build_command("HiGHS", Path("/bin/true"), Path("/tmp/m.mps"),
                                  workdir, time_limit_seconds=10, solver_seed=42)
            command = self._puppet_command(workdir, sleep=0, code=0,
                                           options_file=built.options_file)
            run_cell(_build("HiGHS"), command, workdir, time_limit_seconds=10,
                     watchdog_grace=5, gnu_time=self.gnu_time, run_id="r4")
            self.assertIn("random_seed = 42", (workdir / "options").read_text())


class LoggingTests(HarnessFixture):
    def _log(self):
        stream = io.StringIO()
        return Logger(stream, timestamps=False), stream

    def _kinds(self, stream):
        return [json.loads(line)["event_kind"] for line in stream.getvalue().splitlines()]

    def test_normal_run_logs_started_and_finished_only(self):
        log, stream = self._log()
        with tempfile.TemporaryDirectory() as work:
            workdir = Path(work)
            run_cell(_build(), self._puppet_command(workdir, 0, 0), workdir,
                     time_limit_seconds=10, watchdog_grace=5, gnu_time=self.gnu_time,
                     run_id="r1", log=log)
        kinds = self._kinds(stream)
        self.assertIn("run_cell.started", kinds)
        self.assertIn("run_cell.finished", kinds)
        self.assertNotIn("watchdog.fired", kinds)

    def test_watchdog_run_logs_fired(self):
        log, stream = self._log()
        with tempfile.TemporaryDirectory() as work:
            workdir = Path(work)
            run_cell(_build(), self._puppet_command(workdir, 30, 0), workdir,
                     time_limit_seconds=1, watchdog_grace=1, gnu_time=self.gnu_time,
                     run_id="r2", log=log)
        self.assertIn("watchdog.fired", self._kinds(stream))


if __name__ == "__main__":
    unittest.main()

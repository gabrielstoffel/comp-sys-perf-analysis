"""Tests for pipeline.command (feature 003 T3): per-solver command building.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import io
import json
import unittest
from pathlib import Path

from pipeline.solvers.command import (
    CommandError,
    build_command,
    rejected_options,
)
from pipeline.logger import Logger

BIN = Path("/nix/store/x/bin/solver")
MPS = Path("/tmp/scpa1.mps")
WORK = Path("/tmp/run")


class BuildCommandTests(unittest.TestCase):
    def test_glpk_argv(self):
        cmd = build_command("GLPK", BIN, MPS, WORK, time_limit_seconds=60, solver_seed=None)
        self.assertEqual(cmd.argv, [
            str(BIN), "--freemps", str(MPS), "--tmlim", "60", "-w", str(WORK / "solution"),
        ])
        self.assertIsNone(cmd.options_file)
        self.assertEqual(cmd.solution_file, WORK / "solution")
        self.assertEqual(cmd.one_thread_by, "construction")

    def test_glpk_rejects_a_seed(self):
        with self.assertRaises(CommandError):
            build_command("GLPK", BIN, MPS, WORK, time_limit_seconds=60, solver_seed=7)

    def test_cbc_argv_has_no_threads_flag(self):
        cmd = build_command("CBC", BIN, MPS, WORK, time_limit_seconds=60, solver_seed=1337)
        self.assertNotIn("-threads", cmd.argv)
        self.assertEqual(cmd.argv, [
            str(BIN), str(MPS), "-seconds", "60", "-randomSeed", "1337",
            "-solve", "-solution", str(WORK / "solution"),
        ])
        self.assertEqual(cmd.one_thread_by, "build")

    def test_cbc_needs_a_seed(self):
        with self.assertRaises(CommandError):
            build_command("CBC", BIN, MPS, WORK, time_limit_seconds=60, solver_seed=None)

    def test_highs_uses_an_options_file(self):
        cmd = build_command("HiGHS", BIN, MPS, WORK, time_limit_seconds=60, solver_seed=42)
        self.assertEqual(cmd.argv, [
            str(BIN), "--options_file", str(WORK / "options"),
            "--solution_file", str(WORK / "solution"), str(MPS),
        ])
        name, contents = cmd.options_file
        self.assertEqual(name, "options")
        self.assertIn("threads = 1", contents)
        self.assertIn("random_seed = 42", contents)
        self.assertIn("time_limit = 60", contents)

    def test_highs_needs_a_seed(self):
        with self.assertRaises(CommandError):
            build_command("HiGHS", BIN, MPS, WORK, time_limit_seconds=60, solver_seed=None)

    def test_unknown_solver(self):
        with self.assertRaises(CommandError):
            build_command("SCIP", BIN, MPS, WORK, time_limit_seconds=60, solver_seed=1)


class RejectedOptionsTests(unittest.TestCase):
    def test_cbc_all_accepted(self):
        log = "seconds was changed from 1e+09 to 60\nrandomSeed was changed from 0 to 1337\n"
        self.assertEqual(rejected_options("CBC", log), [])

    def test_cbc_reports_ignored_option(self):
        log = "No match for threads - ? for list of commands\nResult - Optimal solution found\n"
        self.assertEqual(rejected_options("CBC", log), ["threads"])

    def test_highs_new_version_echoes_and_is_accepted(self):
        # HiGHS 1.15.1 echoes each option; no rejection error means all taken.
        log = ("Set option threads to 1\nSet option random_seed to 42\n"
               "Set option time_limit to 60\n")
        self.assertEqual(rejected_options("HiGHS", log), [])

    def test_highs_old_version_silent_is_accepted(self):
        # HiGHS 1.2.2 / 1.9.0 accept options silently: no "Set option" lines and
        # no rejection error -> nothing is rejected (regression for the false
        # warnings the smoke test surfaced).
        log = ("Running HiGHS 1.2.1 [date: ...]\nPresolving model\n"
               "Solving report\n  Status Optimal\n  Primal bound 429\n")
        self.assertEqual(rejected_options("HiGHS", log), [])

    def test_highs_reports_a_rejected_option(self):
        # A genuinely bad option: HiGHS names it in an error (fix 003).
        log = "ERROR:   Error parsing options: Option 'thread' does not exist\n"
        self.assertEqual(rejected_options("HiGHS", log), ["thread"])

    def test_glpk_has_no_option_echo(self):
        self.assertEqual(rejected_options("GLPK", "anything"), [])


class LoggingTests(unittest.TestCase):
    def _log(self):
        stream = io.StringIO()
        return Logger(stream, timestamps=False), stream

    def _kinds(self, stream):
        return [json.loads(line)["event_kind"] for line in stream.getvalue().splitlines()]

    def test_build_logs_command_built(self):
        log, stream = self._log()
        build_command("HiGHS", BIN, MPS, WORK, time_limit_seconds=60, solver_seed=42, log=log)
        built = [json.loads(line) for line in stream.getvalue().splitlines()
                 if json.loads(line)["event_kind"] == "command.built"]
        self.assertEqual(len(built), 1)
        self.assertEqual(built[0]["data"]["one_thread_by"], "option")
        self.assertEqual(built[0]["data"]["seed"], 42)

    def test_unknown_solver_logs_invalid(self):
        log, stream = self._log()
        with self.assertRaises(CommandError):
            build_command("SCIP", BIN, MPS, WORK, time_limit_seconds=60, solver_seed=1, log=log)
        self.assertIn("command.invalid", self._kinds(stream))

    def test_rejected_option_logs_warn(self):
        log, stream = self._log()
        rejected_options("CBC", "No match for threads - ?\n", log=log)
        lines = [json.loads(line) for line in stream.getvalue().splitlines()]
        rejected = [e for e in lines if e["event_kind"] == "option.rejected"]
        self.assertEqual(len(rejected), 1)
        self.assertEqual(rejected[0]["level"], "warn")
        self.assertEqual(rejected[0]["data"]["option"], "threads")

    def test_accepted_options_log_info(self):
        log, stream = self._log()
        rejected_options("HiGHS", "Set option threads to 1\nSet option random_seed to 42\n"
                                  "Set option time_limit to 60\n", log=log)
        self.assertIn("options.accepted", self._kinds(stream))


if __name__ == "__main__":
    unittest.main()

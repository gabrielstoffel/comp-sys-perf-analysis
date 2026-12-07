"""Tests for pipeline.results: raw solver output -> tidy table.

The per-solver readers are pure (text in, SolverResult out) and tested with
small fixtures in each solver's real format. The table assembly (collect) is
tested against a real pilot campaign under data/runs/, so the parser is checked
against the exact output it will process.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from pathlib import Path

from pipeline.analysis.results import (
    STATUS_ERROR,
    STATUS_FEASIBLE_LIMIT,
    STATUS_INFEASIBLE,
    STATUS_OPTIMAL,
    STATUS_TIMEOUT_NO_SOLUTION,
    collect,
    read_result,
    recomputed_gap,
)

REPO = Path(__file__).resolve().parents[3]
RUNS = REPO / "data" / "runs"

# --- fixtures in each solver's real format -----------------------------------

GLPK_OPTIMAL = """\
c Problem:    SCP41
c Status:     INTEGER OPTIMAL
c Objective:  OBJ = 429 (MINimum)
s mip 200 1000 o 429
i 1 1
"""
GLPK_LIMIT = """\
c Status:     INTEGER NON-OPTIMAL
c Objective:  OBJ = 34 (MINimum)
s mip 500 5000 f 34
"""
# GLPK 4.57 writes an older raw format with the same --write option (real file head,
# data/runs/harness-20261206T233832-0300/raw/glpk-4_57__scpa1__r1/solution).
GLPK_457_OPTIMAL = "300 3000\n5 253\n1\n1\n3\n"
GLPK_457_FEASIBLE = "500 5000\n2 34\n1\n2\n"
GLPK_457_NO_SOLUTION = "500 5000\n1 0\n"
GLPK_LIMIT_LOG = "+  7016: mip =   3.400000000e+01 >=   2.200000000e+01  35.3% (221; 14)\n"

CBC_OPTIMAL = "Optimal - objective value 429.00000000\n      0 X000001  1  1\n"
CBC_LIMIT = "Stopped on time - objective value 29.00000000\n      0 X000001  1  1\n"
CBC_LIMIT_LOG = (
    "Cbc0010I After 600 nodes, 223 on tree, 29 best solution, best possible 21.379416 (40s)\n"
    "Cbc0010I After 700 nodes, 255 on tree, 29 best solution, best possible 21.379416 (41s)\n"
)

HIGHS_OPTIMAL = """\
Model status
Optimal

# Primal solution values
Feasible
Objective 429
"""
HIGHS_LIMIT = """\
Model status
Time limit reached

# Primal solution values
Feasible
Objective 29
"""
HIGHS_LIMIT_LOG = """\
Solving report
  Primal bound      29
  Dual bound        24
  Gap               17.24% (tolerance: 0.01%)
  Nodes             123
"""


class GlpkTests(unittest.TestCase):
    def test_optimal(self):
        r = read_result("GLPK", GLPK_OPTIMAL, "")
        self.assertEqual(r.status, STATUS_OPTIMAL)
        self.assertEqual(r.objective, 429.0)

    def test_feasible_at_limit_reads_dual_from_log(self):
        r = read_result("GLPK", GLPK_LIMIT, GLPK_LIMIT_LOG)
        self.assertEqual(r.status, STATUS_FEASIBLE_LIMIT)
        self.assertEqual(r.objective, 34.0)
        self.assertEqual(r.dual_bound, 22.0)

    def test_no_solution_line_is_error(self):
        r = read_result("GLPK", "c Status: whatever\n", "")
        self.assertEqual(r.status, STATUS_ERROR)

    def test_old_raw_format_optimal(self):
        r = read_result("GLPK", GLPK_457_OPTIMAL, "")
        self.assertEqual(r.status, STATUS_OPTIMAL)
        self.assertEqual(r.objective, 253.0)
        self.assertIn("raw mip 300 3000", r.evidence)

    def test_old_raw_format_feasible_reads_dual_from_log(self):
        r = read_result("GLPK", GLPK_457_FEASIBLE, GLPK_LIMIT_LOG)
        self.assertEqual(r.status, STATUS_FEASIBLE_LIMIT)
        self.assertEqual(r.objective, 34.0)
        self.assertEqual(r.dual_bound, 22.0)

    def test_old_raw_format_without_solution(self):
        r = read_result("GLPK", GLPK_457_NO_SOLUTION, "")
        self.assertNotEqual(r.status, STATUS_OPTIMAL)
        self.assertIsNone(r.objective)

    def test_unrecognised_text_stays_an_error(self):
        for text in ("", "hello\nworld\n", "300 3000\n9 253\n", "300 3000\n5\n", "300 3000\n5 abc\n"):
            with self.subTest(text=text):
                self.assertEqual(read_result("GLPK", text, "").status, STATUS_ERROR)


class CbcTests(unittest.TestCase):
    def test_optimal(self):
        r = read_result("CBC", CBC_OPTIMAL, "")
        self.assertEqual(r.status, STATUS_OPTIMAL)
        self.assertEqual(r.objective, 429.0)

    def test_stopped_on_time_reads_best_possible(self):
        r = read_result("CBC", CBC_LIMIT, CBC_LIMIT_LOG)
        self.assertEqual(r.status, STATUS_FEASIBLE_LIMIT)
        self.assertEqual(r.objective, 29.0)
        self.assertEqual(r.dual_bound, 21.379416)
        self.assertEqual(r.nodes, 700)

    def test_empty_solution_is_error(self):
        r = read_result("CBC", "", "")
        self.assertEqual(r.status, STATUS_ERROR)

    def test_infeasible(self):
        r = read_result("CBC", "Infeasible\n", "")
        self.assertEqual(r.status, STATUS_INFEASIBLE)


class HighsTests(unittest.TestCase):
    def test_optimal(self):
        r = read_result("HiGHS", HIGHS_OPTIMAL, "")
        self.assertEqual(r.status, STATUS_OPTIMAL)
        self.assertEqual(r.objective, 429.0)

    def test_time_limit_reads_dual_and_gap(self):
        r = read_result("HiGHS", HIGHS_LIMIT, HIGHS_LIMIT_LOG)
        self.assertEqual(r.status, STATUS_FEASIBLE_LIMIT)
        self.assertEqual(r.objective, 29.0)
        self.assertEqual(r.dual_bound, 24.0)
        self.assertEqual(r.solver_gap_raw, "17.24%")
        self.assertEqual(r.nodes, 123)

    def test_time_limit_without_objective_is_no_solution(self):
        text = "Model status\nTime limit reached\n\n# Primal solution values\nInfeasible\n"
        r = read_result("HiGHS", text, "")
        self.assertEqual(r.status, STATUS_TIMEOUT_NO_SOLUTION)


class UnknownSolverTests(unittest.TestCase):
    def test_unknown_solver_is_error(self):
        r = read_result("SCIP", "anything", "")
        self.assertEqual(r.status, STATUS_ERROR)


class RecomputedGapTests(unittest.TestCase):
    def test_gap_from_objective_and_dual(self):
        # CBC scpnre1: (29 - 21.379416) / 29
        self.assertAlmostEqual(recomputed_gap(29.0, 21.379416), 0.262778, places=5)

    def test_zero_gap_on_proof(self):
        self.assertEqual(recomputed_gap(429.0, 429.0), 0.0)

    def test_none_when_missing_dual(self):
        self.assertIsNone(recomputed_gap(29.0, None))


class CollectTests(unittest.TestCase):
    """Run collect against a real pilot campaign, if it is present."""

    def _latest(self, design_name):
        if not RUNS.is_dir():
            return None
        import json
        for run_dir in sorted(RUNS.glob("harness-*"), reverse=True):
            manifest = run_dir / "manifest.json"
            if manifest.is_file():
                data = json.loads(manifest.read_text())
                if data.get("design", "").endswith(design_name):
                    return run_dir
        return None

    def test_collect_matches_runs_csv_and_parses_scp41(self):
        run_dir = self._latest("pilot-fixed.csv") or self._latest("smoke.csv")
        if run_dir is None:
            self.skipTest("no pilot/smoke campaign on disk")

        import csv as _csv
        with (run_dir / "runs.csv").open() as handle:
            expected = list(_csv.DictReader(handle))
        rows = collect(run_dir)
        self.assertEqual(len(rows), len(expected))

        # Every scp41 cell is the published optimum 429, proved by all solvers.
        scp41 = [r for r in rows if r["instance"] == "scp41"]
        self.assertTrue(scp41)
        for r in scp41:
            self.assertEqual(r["status"], STATUS_OPTIMAL)
            self.assertEqual(float(r["objective"]), 429.0)


if __name__ == "__main__":
    unittest.main()

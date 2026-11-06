"""Regression tests for log/solution parsing and Set Covering verification.

Fixtures in tests/fixtures/ are solver outputs; the only edit is that this checkout's
absolute path in log lines was replaced by "<project>" (and /tmp paths by "<case>"):
* cbc-2.10.13-*, highs-1.15.1-*: copied from data/runs/smoke-20261105T012213-0300/raw/
  (record removed from the tree; it exists at commit 017717e)
* glpk-4.60-*, glpk-5.0-*, highs-1.2.2-*: produced on 2026-11-05 while fixing the harness
  (glpk-4.60 and highs-1.2.2 with a 5 s limit on scpnre1).

Run: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from orlib_scp_to_mps import read_orlib  # noqa: E402
from solver_results import harness_gap, parse, verify_cover  # noqa: E402
from solver_targets import TARGETS, banner_version  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"


def outcome(name: str, solver: str):
    return parse(solver, (FIXTURES / f"{name}.log").read_text(encoding="utf-8"), FIXTURES / f"{name}.sol")


def instance(name: str):
    return read_orlib(ROOT / "data" / "raw" / "orlib" / f"{name}.txt")


class ParserTests(unittest.TestCase):
    def check(self, name, solver, status, objective, dual, nodes):
        result = outcome(name, solver)
        self.assertEqual(result.status, status)
        self.assertAlmostEqual(result.objective, objective, places=6)
        self.assertAlmostEqual(result.dual_bound, dual, places=6)
        self.assertEqual(result.nodes, nodes)
        data = instance(name.split("-")[2])
        self.assertEqual(verify_cover(data.costs, data.rows, result.columns, result.objective)[0], "ok")
        return result

    def test_glpk_optimal(self):
        self.check("glpk-5.0-scp41-optimal", "GLPK", "optimal", 429, 429, 1)

    def test_glpk_460_time_limit(self):
        result = self.check("glpk-4.60-scpnre1-timelimit", "GLPK", "feasible_limit", 42, 22, 0)
        self.assertEqual(result.solver_gap_raw, "47.6%")

    def test_cbc_optimal(self):
        self.check("cbc-2.10.13-scp41-optimal", "CBC", "optimal", 429, 429, 0)

    def test_cbc_time_limit(self):
        result = self.check("cbc-2.10.13-scpnre1-timelimit", "CBC", "feasible_limit", 29, 21.379, 2400)
        self.assertAlmostEqual(result.gap_percent, 100 * (29 - 21.379) / 29, places=6)

    def test_highs_115_optimal(self):
        # The bug fixed in specs/fixes/004: this case was recorded as "unclassified".
        self.check("highs-1.15.1-scp41-optimal", "HiGHS", "optimal", 429, 429, 1)

    def test_highs_115_time_limit(self):
        self.check("highs-1.15.1-scpnre1-timelimit", "HiGHS", "feasible_limit", 29, 25, 3091)

    def test_highs_122_time_limit(self):
        self.check("highs-1.2.2-scpnre1-timelimit", "HiGHS", "feasible_limit", 29, 22, 0)


class VerificationTests(unittest.TestCase):
    def setUp(self):
        data = instance("scp41")
        self.costs, self.rows = data.costs, data.rows
        self.columns = outcome("glpk-5.0-scp41-optimal", "GLPK").columns

    def test_uncovered_row_detected(self):
        columns = dict(self.columns)
        chosen = next(column for column, value in columns.items() if value == 1 and column in self.rows[0])
        for column in self.rows[0]:
            columns[column] = 0.0
        check, _ = verify_cover(self.costs, self.rows, columns, 429 - self.costs[chosen - 1])
        self.assertTrue(check.startswith("uncovered_rows:"))

    def test_cost_mismatch_detected(self):
        self.assertEqual(verify_cover(self.costs, self.rows, self.columns, 428)[0], "cost_mismatch")

    def test_no_solution(self):
        self.assertEqual(verify_cover(self.costs, self.rows, {}, None)[0], "no_solution")

    def test_gap_formula(self):
        self.assertAlmostEqual(harness_gap(29, 25), 100 * 4 / 29)
        self.assertIsNone(harness_gap(None, 25))


class BannerTests(unittest.TestCase):
    def test_banners(self):
        samples = {
            ("GLPK", "GLPSOL: GLPK LP/MIP Solver, v4.60\n"): "4.60",
            ("GLPK", "GLPSOL--GLPK LP/MIP Solver 5.0\n"): "5.0",
            ("CBC", "Welcome to the CBC MILP Solver \nVersion: 2.9.10 \n"): "2.9.10",
            ("HiGHS", "Running HiGHS 1.2.1 [date: 1980-01-01, git hash: n/a]\n"): "1.2.1",
            ("HiGHS", "Running HiGHS 1.15.1 (git hash: n/a): Copyright"): "1.15.1",
        }
        for (solver, text), expected in samples.items():
            self.assertEqual(banner_version(solver, text), expected)

    def test_highs_122_reports_121(self):
        target = next(t for t in TARGETS if t.attr == "highs-1_2_2")
        self.assertEqual(target.reported_version, "1.2.1")


if __name__ == "__main__":
    unittest.main()

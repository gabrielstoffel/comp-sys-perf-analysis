"""Tests for pipeline.make_design (DOE generator).

main() reads the catalogue through Nix, so it is not exercised here. The row
building, the seed rules and the ordering are pure and tested, including that
the generated CSV is accepted by the real design reader (pipeline.design).

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest
from datetime import date

from pipeline.design.design import parse_design, validate
from pipeline.design.make_design import DesignParams, build_design, rows_to_csv
from pipeline.solvers.solvers import SolverTarget


def _target(attr, solver, version) -> SolverTarget:
    return SolverTarget(
        attr=attr, solver=solver, version=version, release_date=date(2020, 1, 1),
        toolchain="current", nixpkgs="x", compiler="16.2.0", executable="x",
        reported_version=version, out_path=None)


# Two solvers, one with a seed (CBC) and one without (GLPK), plus two versions of
# one of them, to exercise the nested factor and the seed rule.
TARGETS = [
    _target("glpk-4_60", "GLPK", "4.60"),
    _target("glpk-5_0", "GLPK", "5.0"),
    _target("cbc-2_10_13", "CBC", "2.10.13"),
]


def _params(**over) -> DesignParams:
    base = dict(name="t", targets_spec="current", instances=("scp41", "scpa1"),
                repetitions=3, seed_mode="varying", master_seed=1000,
                order_seed=42, time_limit_seconds=60)
    base.update(over)
    return DesignParams(**base)


class ShapeTests(unittest.TestCase):
    def test_row_count_is_targets_times_instances_times_repetitions(self):
        rows = build_design(TARGETS, _params())
        self.assertEqual(len(rows), 3 * 2 * 3)

    def test_every_cell_appears_exactly_r_times(self):
        rows = build_design(TARGETS, _params(repetitions=3))
        counts = {}
        for row in rows:
            key = (row["build_attr"], row["instance"])
            counts[key] = counts.get(key, 0) + 1
        self.assertEqual(set(counts.values()), {3})
        self.assertEqual(len(counts), 3 * 2)   # full factorial of targets x instances

    def test_order_is_1_to_n_without_gaps(self):
        rows = build_design(TARGETS, _params())
        orders = sorted(row["order"] for row in rows)
        self.assertEqual(orders, list(range(1, len(rows) + 1)))


class OrderTests(unittest.TestCase):
    def test_same_order_seed_gives_identical_csv(self):
        a = rows_to_csv(build_design(TARGETS, _params(order_seed=7)))
        b = rows_to_csv(build_design(TARGETS, _params(order_seed=7)))
        self.assertEqual(a, b)

    def test_different_order_seed_changes_the_order(self):
        a = [r["run_id"] for r in build_design(TARGETS, _params(order_seed=1))]
        b = [r["run_id"] for r in build_design(TARGETS, _params(order_seed=2))]
        self.assertNotEqual(a, b)
        self.assertEqual(sorted(a), sorted(b))   # same cells, different order

    def test_repetitions_of_a_cell_are_not_all_adjacent(self):
        # Randomising the whole campaign should spread a cell's repetitions out,
        # not leave them back to back (that would be pseudo-replication).
        rows = sorted(build_design(TARGETS, _params(repetitions=3, order_seed=5)),
                      key=lambda r: r["order"])
        positions = [i for i, r in enumerate(rows)
                     if (r["build_attr"], r["instance"]) == ("glpk-5_0", "scp41")]
        self.assertEqual(len(positions), 3)
        self.assertNotEqual(positions, [positions[0], positions[0] + 1, positions[0] + 2])


class SeedTests(unittest.TestCase):
    def test_glpk_never_gets_a_seed(self):
        rows = build_design(TARGETS, _params(seed_mode="varying"))
        for row in rows:
            if row["solver"] == "GLPK":
                self.assertEqual(row["solver_seed"], "")

    def test_fixed_mode_uses_the_master_seed_every_repetition(self):
        rows = build_design(TARGETS, _params(seed_mode="fixed", master_seed=1000))
        cbc = [r for r in rows if r["solver"] == "CBC"]
        self.assertTrue(cbc)
        for row in cbc:
            self.assertEqual(row["solver_seed"], 1000)

    def test_varying_mode_differs_per_repetition(self):
        rows = build_design(TARGETS, _params(seed_mode="varying", master_seed=1000))
        seeds = {row["repetition"]: row["solver_seed"]
                 for row in rows if row["solver"] == "CBC"}
        self.assertEqual(seeds, {1: 1001, 2: 1002, 3: 1003})

    def test_varying_seed_matches_across_solvers_for_the_same_repetition(self):
        # CBC and HiGHS at repetition k must get the same seed, so a repetition
        # is comparable between solvers.
        targets = TARGETS + [_target("highs-1_15_1", "HiGHS", "1.15.1")]
        rows = build_design(targets, _params(seed_mode="varying", master_seed=1000))
        for rep in (1, 2, 3):
            seeds = {row["solver_seed"] for row in rows
                     if row["repetition"] == rep and row["solver"] in ("CBC", "HiGHS")}
            self.assertEqual(len(seeds), 1, f"repetition {rep} seeds differ: {seeds}")


class RoundTripTests(unittest.TestCase):
    """The generated CSV must be accepted by the real design reader."""

    def _catalog(self):
        return {t.attr: t for t in TARGETS}

    def test_generated_csv_parses_and_validates(self):
        rows = build_design(TARGETS, _params())
        text = rows_to_csv(rows)

        parsed = parse_design(text)
        self.assertEqual(len(parsed), len(rows))

        ordered = validate(parsed, self._catalog(), {"scp41", "scpa1"})
        self.assertEqual([r.order for r in ordered], list(range(1, len(rows) + 1)))
        # GLPK rows come back with no seed; CBC rows with an int seed.
        for row in ordered:
            if row.solver == "GLPK":
                self.assertIsNone(row.solver_seed)
            else:
                self.assertIsInstance(row.solver_seed, int)


class PerInstanceOverrideTests(unittest.TestCase):
    """A hard instance can have its own repetition count and time limit; the
    other instances keep the defaults (research-optimal campaign: scpd1 fewer
    reps / longer limit, easy instances r=20 at the default limit)."""

    def test_repetitions_override_affects_only_that_instance(self):
        # scpa1 keeps the default r=3, scpd1 runs r=5.
        params = _params(instances=("scpa1", "scpd1"), repetitions=3,
                         repetitions_per_instance=(("scpd1", 5),))
        rows = build_design(TARGETS, params)
        counts = {}
        for row in rows:
            key = (row["build_attr"], row["instance"])
            counts[key] = counts.get(key, 0) + 1
        for (attr, instance), n in counts.items():
            if instance == "scpd1":
                self.assertEqual(n, 5)
            else:
                self.assertEqual(n, 3)

    def test_time_limit_override_affects_only_that_instance(self):
        params = _params(instances=("scpa1", "scpd1"), time_limit_seconds=60,
                         time_limit_per_instance=(("scpd1", 300),))
        rows = build_design(TARGETS, params)
        for row in rows:
            if row["instance"] == "scpd1":
                self.assertEqual(row["time_limit_seconds"], 300)
            else:
                self.assertEqual(row["time_limit_seconds"], 60)

    def test_no_override_uses_the_defaults(self):
        params = _params(instances=("scpa1", "scpd1"))
        self.assertEqual(params.repetitions_for("scpd1"), params.repetitions)
        self.assertEqual(params.time_limit_for("scpa1"), params.time_limit_seconds)

    def test_row_count_sums_per_instance_repetitions(self):
        # 3 targets x [scpa1 r=3 + scpd1 r=5] = 3*(3+5) = 24 rows.
        params = _params(instances=("scpa1", "scpd1"), repetitions=3,
                         repetitions_per_instance=(("scpd1", 5),))
        rows = build_design(TARGETS, params)
        self.assertEqual(len(rows), 3 * (3 + 5))


if __name__ == "__main__":
    unittest.main()

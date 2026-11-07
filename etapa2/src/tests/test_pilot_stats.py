"""Tests for pipeline.pilot_stats: the CV and the D1 repetition formula.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest

from pipeline.pilot_stats import (
    ci95_halfwidth_fraction,
    coefficient_of_variation,
    repetitions_for_precision,
    t95,
)


class CvTests(unittest.TestCase):
    def test_cv_of_known_sample(self):
        # mean 13.2, stdev ~0.4712 -> CV ~0.0357
        times = [12.9, 13.4, 12.7, 13.1, 13.9]
        self.assertAlmostEqual(coefficient_of_variation(times), 0.0357, places=3)

    def test_single_value_has_zero_cv(self):
        self.assertEqual(coefficient_of_variation([5.0]), 0.0)

    def test_identical_values_have_zero_cv(self):
        self.assertEqual(coefficient_of_variation([2.0, 2.0, 2.0]), 0.0)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            coefficient_of_variation([])


class HalfwidthTests(unittest.TestCase):
    def test_halfwidth_shrinks_with_more_data(self):
        tight = [10.0, 10.1, 9.9, 10.0, 10.05]
        wide = [10.0, 13.0, 7.0, 11.0, 9.0]
        self.assertLess(ci95_halfwidth_fraction(tight), ci95_halfwidth_fraction(wide))

    def test_single_value_halfwidth_is_zero(self):
        self.assertEqual(ci95_halfwidth_fraction([3.0]), 0.0)


class RepetitionsTests(unittest.TestCase):
    def test_low_cv_needs_the_minimum(self):
        # ~1% noise is easily within 5% with the floor of 3 repetitions.
        self.assertEqual(repetitions_for_precision(0.01), 3)

    def test_moderate_cv_lands_in_range(self):
        # The pilot's worst scpa1 cell was ~7.4%. At 5% target this needs more
        # than the cap of 10 repetitions, so it clamps to 10 and the 5% target
        # is NOT reached -- exactly the D1 edge case (record the shortfall).
        import math
        r = repetitions_for_precision(0.074)
        self.assertEqual(r, 10)
        self.assertGreater(t95(r - 1) * 0.074 / math.sqrt(r), 0.05)

    def test_a_cv_that_is_reachable_meets_the_target(self):
        # ~4% noise is reachable within the cap; the chosen r must meet 5%.
        import math
        cv = 0.04
        r = repetitions_for_precision(cv)
        self.assertGreaterEqual(r, 3)
        self.assertLessEqual(r, 10)
        self.assertLessEqual(t95(r - 1) * cv / math.sqrt(r), 0.05)

    def test_huge_cv_is_capped_at_maximum(self):
        self.assertEqual(repetitions_for_precision(0.5), 10)

    def test_zero_cv_is_the_minimum(self):
        self.assertEqual(repetitions_for_precision(0.0), 3)


class T95Tests(unittest.TestCase):
    def test_small_df_is_large(self):
        self.assertGreater(t95(1), 12)

    def test_large_df_approaches_normal(self):
        self.assertAlmostEqual(t95(100), 2.0, places=2)


if __name__ == "__main__":
    unittest.main()

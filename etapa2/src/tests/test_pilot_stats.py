"""Tests for pipeline.pilot_stats: the CV and the D1 repetition formula.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import unittest

from pipeline.analysis.pilot_stats import (
    bootstrap_ci_median,
    ci95_halfwidth_fraction,
    coefficient_of_variation,
    predicted_halfwidth,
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


class PredictedHalfwidthTests(unittest.TestCase):
    def test_shrinks_with_more_repetitions(self):
        # More repetitions -> tighter interval, at the same noise.
        self.assertGreater(predicted_halfwidth(0.15, 10), predicted_halfwidth(0.15, 20))

    def test_matches_the_pilots_r20_number(self):
        # CV 15.1% (worst scpa1 cell, varying seed) at r=20 -> ~7.1%.
        self.assertAlmostEqual(predicted_halfwidth(0.151, 20), 0.071, places=2)

    def test_zero_noise_is_zero(self):
        self.assertEqual(predicted_halfwidth(0.0, 20), 0.0)


class RepetitionsTests(unittest.TestCase):
    """repetitions_for_precision is an exploration helper, not a hard rule; the
    campaign r is chosen from resolving power + budget (r=20). target is required."""

    def test_low_cv_needs_the_minimum(self):
        # ~1% noise is within 5% already at the floor of 3 repetitions.
        self.assertEqual(repetitions_for_precision(0.01, target=0.05), 3)

    def test_reachable_cv_meets_the_target(self):
        cv = 0.04
        r = repetitions_for_precision(cv, target=0.05)
        self.assertLessEqual(predicted_halfwidth(cv, r), 0.05)

    def test_high_cv_clamps_to_the_cap_and_misses_the_target(self):
        # The pilot's 15% CV cannot reach 5% even at the cap of 20 (it gives
        # ~7%); the helper returns the cap and the caller reports the shortfall.
        r = repetitions_for_precision(0.151, target=0.05, maximum=20)
        self.assertEqual(r, 20)
        self.assertGreater(predicted_halfwidth(0.151, r), 0.05)

    def test_zero_cv_is_the_minimum(self):
        self.assertEqual(repetitions_for_precision(0.0, target=0.05), 3)


class T95Tests(unittest.TestCase):
    def test_small_df_is_large(self):
        self.assertGreater(t95(1), 12)

    def test_large_df_approaches_normal(self):
        self.assertAlmostEqual(t95(100), 2.0, places=2)


class BootstrapMedianTests(unittest.TestCase):
    def test_point_is_the_median(self):
        times = [10.0, 11.0, 12.0, 13.0, 14.0]
        point, low, high = bootstrap_ci_median(times)
        self.assertEqual(point, 12.0)
        self.assertLessEqual(low, point)
        self.assertGreaterEqual(high, point)

    def test_single_value_is_zero_width(self):
        self.assertEqual(bootstrap_ci_median([7.0]), (7.0, 7.0, 7.0))

    def test_identical_values_give_zero_width(self):
        point, low, high = bootstrap_ci_median([3.0, 3.0, 3.0, 3.0])
        self.assertEqual((point, low, high), (3.0, 3.0, 3.0))

    def test_reproducible_with_same_seed(self):
        times = [1.0, 2.0, 2.5, 9.0, 3.0, 2.2]
        self.assertEqual(bootstrap_ci_median(times, seed=1),
                         bootstrap_ci_median(times, seed=1))

    def test_interval_brackets_the_median(self):
        times = [5.0, 5.2, 4.8, 5.1, 20.0, 4.9, 5.3, 5.0]
        point, low, high = bootstrap_ci_median(times, resamples=3000, seed=0)
        self.assertLessEqual(low, point)
        self.assertLessEqual(point, high)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            bootstrap_ci_median([])


if __name__ == "__main__":
    unittest.main()

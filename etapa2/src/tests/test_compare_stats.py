"""Tests for pipeline.analysis.compare_stats.

Run from etapa2/src:  python3 -m unittest discover -s tests -v
"""

from __future__ import annotations

import math
import unittest

from pipeline.analysis.compare_stats import (
    detectable_ratio,
    lag1_autocorrelation,
    log_ratio_summary,
    mean_ci,
    normal_qq,
    replicates_needed,
    version_key,
)
from pipeline.analysis.pilot_stats import t95


class VersionKeyTests(unittest.TestCase):
    def test_numeric_not_lexicographic_order(self):
        versions = ["2.10.5", "2.9.10", "2.8.13", "2.10.13"]
        self.assertEqual(sorted(versions, key=version_key),
                         ["2.8.13", "2.9.10", "2.10.5", "2.10.13"])

    def test_two_part_version(self):
        self.assertLess(version_key("4.65"), version_key("5.0"))

    def test_rejects_non_numeric(self):
        with self.assertRaises(ValueError):
            version_key("1.2.x")


class MeanCiTests(unittest.TestCase):
    def test_known_sample(self):
        # mean 3, stdev sqrt(2.5)=1.5811, n=5, t(4)=2.776 -> half = 1.963
        mean, low, high = mean_ci([1, 2, 3, 4, 5])
        self.assertAlmostEqual(mean, 3.0)
        self.assertAlmostEqual(high - mean, 2.776 * math.sqrt(2.5) / math.sqrt(5), places=6)
        self.assertAlmostEqual(mean - low, high - mean)

    def test_single_value_has_no_interval(self):
        mean, low, high = mean_ci([4.0])
        self.assertEqual(mean, 4.0)
        self.assertTrue(math.isnan(low) and math.isnan(high))

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            mean_ci([])


class LogRatioSummaryTests(unittest.TestCase):
    def test_halving_is_ratio_one_half(self):
        s = log_ratio_summary([math.log(0.5)] * 4)
        self.assertAlmostEqual(s["ratio"], 0.5)
        self.assertEqual(s["n"], 4)

    def test_interval_around_zero_contains_ratio_one(self):
        s = log_ratio_summary([-0.1, 0.1, -0.05, 0.05])
        self.assertLess(s["ratio_low"], 1.0)
        self.assertGreater(s["ratio_high"], 1.0)

    def test_clear_speedup_excludes_one(self):
        s = log_ratio_summary([-0.7, -0.6, -0.8, -0.5, -0.65])
        self.assertLess(s["ratio_high"], 1.0)


class Lag1Tests(unittest.TestCase):
    def test_alternating_sequence_is_negative(self):
        self.assertLess(lag1_autocorrelation([1, -1] * 10), -0.9)

    def test_trend_is_positive(self):
        self.assertGreater(lag1_autocorrelation(list(range(30))), 0.9)

    def test_too_short_or_constant_is_nan(self):
        self.assertTrue(math.isnan(lag1_autocorrelation([1, 2])))
        self.assertTrue(math.isnan(lag1_autocorrelation([3, 3, 3, 3])))


class NormalQqTests(unittest.TestCase):
    def test_symmetric_and_sorted(self):
        theoretical, sample = normal_qq([3, 1, 2, 5, 4])
        self.assertEqual(sample, [1, 2, 3, 4, 5])
        self.assertAlmostEqual(theoretical[0], -theoretical[-1])
        self.assertAlmostEqual(theoretical[2], 0.0)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            normal_qq([])


class ReplicatesTests(unittest.TestCase):
    def test_matches_t_condition(self):
        sd, effect = 0.3, 0.10
        n = replicates_needed(sd, effect)
        target = math.log1p(effect)
        self.assertLess(t95(n - 1) * sd / math.sqrt(n), target)
        self.assertGreaterEqual(t95(n - 2) * sd / math.sqrt(n - 1), target)

    def test_smaller_effect_needs_more(self):
        self.assertGreater(replicates_needed(0.3, 0.05), replicates_needed(0.3, 0.25))

    def test_zero_sd_needs_two(self):
        self.assertEqual(replicates_needed(0.0, 0.1), 2)

    def test_rejects_bad_arguments(self):
        with self.assertRaises(ValueError):
            replicates_needed(0.3, 0)

    def test_detectable_ratio_shrinks_with_n(self):
        self.assertLess(detectable_ratio(0.3, 16), detectable_ratio(0.3, 4))
        self.assertEqual(detectable_ratio(0.3, 1), math.inf)


if __name__ == "__main__":
    unittest.main()

"""Small statistics helpers for the pilot analysis.

These are the formulas the pilot notebook uses to turn measured times into the
campaign's parameters (etapa2/10-piloto.md). They live here, with tests, because
they are reusable and easy to get subtly wrong; the interpretation and the
figures stay in the notebook, where the reasoning belongs (LITERAL).

Everything operates on a list of wall-clock times (seconds) of the repetitions of
one cell — one solver version solving one instance.

    times = [12.9, 13.4, 12.7, 13.1, 13.9]
    coefficient_of_variation(times)      # ~0.036  (3.6%)
    repetitions_for_precision(cv=0.036)  # how many repetitions the campaign needs
"""

from __future__ import annotations

import math
import statistics

# Student's t for a 95% two-sided confidence interval, by degrees of freedom
# (df = r - 1). Enough rows for the repetition counts the pilot can reach; beyond
# the table we fall back to the normal value 1.96. Source: standard t-tables.
_T95 = {
    1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
    8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145,
    15: 2.131, 20: 2.086, 30: 2.042, 60: 2.000,
}


def t95(df: int) -> float:
    """The two-sided 95% Student's t value for df degrees of freedom.

    Uses the nearest tabulated df at or below the one asked (conservative: a
    slightly larger t), and 1.96 for large df.
    """
    if df < 1:
        return _T95[1]
    for key in sorted(_T95, reverse=True):
        if df >= key:
            return _T95[key]
    return _T95[1]


def coefficient_of_variation(times: list[float]) -> float:
    """The CV: standard deviation divided by the mean, a unitless measure of
    relative spread. 0 for a single value. Raises on an empty list."""
    if not times:
        raise ValueError("no times given")
    if len(times) == 1:
        return 0.0
    mean = statistics.mean(times)
    if mean == 0:
        return 0.0
    return statistics.stdev(times) / mean


def ci95_halfwidth_fraction(times: list[float]) -> float:
    """The 95% CI half-width of the mean, as a fraction of the mean.

    This is the "margin of error" of the mean, relative to the mean itself:
    ``t * s / (sqrt(n) * mean)``. It is what decision D1 drives below a target.
    """
    n = len(times)
    if n < 2:
        return 0.0
    mean = statistics.mean(times)
    if mean == 0:
        return 0.0
    std = statistics.stdev(times)
    return t95(n - 1) * std / (math.sqrt(n) * mean)


def repetitions_for_precision(cv: float, target: float = 0.05,
                              minimum: int = 3, maximum: int = 10) -> int:
    """How many repetitions make the 95% CI half-width of the mean <= target
    (default 5%), given a coefficient of variation ``cv`` (decision D1).

    Solves ``t(r-1) * cv / sqrt(r) <= target`` for r. Because t depends on r,
    this iterates: start at the minimum, grow r until the predicted half-width
    meets the target, and clamp to [minimum, maximum].
    """
    if cv <= 0:
        return minimum

    for r in range(minimum, maximum + 1):
        predicted_halfwidth = t95(r - 1) * cv / math.sqrt(r)
        if predicted_halfwidth <= target:
            return r
    return maximum

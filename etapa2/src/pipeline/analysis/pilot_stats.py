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
import random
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
    ``t * s / (sqrt(n) * mean)``. Report it with every mean so a reader sees the
    uncertainty (aula 01); it is not compared against a fixed threshold.
    """
    n = len(times)
    if n < 2:
        return 0.0
    mean = statistics.mean(times)
    if mean == 0:
        return 0.0
    std = statistics.stdev(times)
    return t95(n - 1) * std / (math.sqrt(n) * mean)


def predicted_halfwidth(cv: float, r: int) -> float:
    """The 95% CI half-width of the mean (as a fraction of the mean) we would get
    with ``r`` repetitions at a coefficient of variation ``cv``.

    ``t(r-1) * cv / sqrt(r)``. Used to report the precision a chosen r achieves,
    and to compare precision across candidate r values. There is no fixed target:
    the class does not prescribe one (aula 09/05). What matters is reporting the
    interval honestly and whether it is small enough to tell the versions apart.
    """
    if cv <= 0 or r < 2:
        return 0.0
    return t95(r - 1) * cv / math.sqrt(r)


def repetitions_for_precision(cv: float, target: float,
                              minimum: int = 3, maximum: int = 20) -> int:
    """The smallest r in [minimum, maximum] whose 95% CI half-width is <= target.

    A helper for exploring the precision/cost trade-off, NOT a hard rule: we do
    not gate the campaign on a fixed target (the class prescribes none). The
    campaign's r is chosen from resolving power and the time budget — see the
    pilot notebook and etapa2/10-piloto.md. Returns ``maximum`` when even that
    does not reach ``target`` (the caller reports the shortfall).
    """
    if cv <= 0:
        return minimum

    for r in range(minimum, maximum + 1):
        if predicted_halfwidth(cv, r) <= target:
            return r
    return maximum


def bootstrap_ci_median(times: list[float], confidence: float = 0.95,
                        resamples: int = 2000, seed: int = 0) -> tuple[float, float, float]:
    """The median wall time and a bootstrap confidence interval around it.

    For the campaign's time-to-optimum figures (F1/F2) we summarise each cell by
    its median, not its mean: a few repetitions can be skewed, and the median is
    robust to a stray slow run. A parametric half-width (ci95_halfwidth_fraction)
    assumes a roughly normal mean; the median has no such tidy formula, so we use
    the **bootstrap** — resample the measured times with replacement many times,
    take the median of each resample, and read the interval off the spread of
    those medians (aula 01: report the uncertainty, not just the point).

    Returns ``(median, low, high)`` in seconds. The seed is fixed so the figure
    is reproducible; ``resamples`` trades compute for a smoother interval.
    Raises on an empty list; a single value gives a zero-width interval.
    """
    if not times:
        raise ValueError("no times given")

    point = statistics.median(times)
    if len(times) == 1:
        return point, point, point

    # Resample with replacement, keeping the median of each resample. A fixed
    # local RNG keeps the figure reproducible without touching global state.
    rng = random.Random(seed)
    n = len(times)
    medians = []
    for _ in range(resamples):
        sample = [times[rng.randrange(n)] for _ in range(n)]
        medians.append(statistics.median(sample))
    medians.sort()

    # The two-sided interval: drop the bottom and top tails. For 95% we keep the
    # 2.5th to the 97.5th percentile of the bootstrap medians.
    tail = (1.0 - confidence) / 2.0
    low_index = int(tail * resamples)
    high_index = int((1.0 - tail) * resamples) - 1
    if high_index < low_index:
        high_index = low_index
    low = medians[low_index]
    high = medians[high_index]
    return point, low, high

"""Statistics for comparing solver versions (campaign 3).

The formulas the campaign-3 notebook uses to compare alternatives with
confidence intervals, kept here with tests because they are easy to get subtly
wrong. Interpretation and figures stay in the notebook.

The method follows the course lesson "Comparing alternatives with confidence
intervals":

* the instance is the block: two versions are measured on the same instance, so
  the analysis is on the DIFFERENCE of log-times (= the log of the time ratio),
  because an instance multiplies the time of every version (multiplicative
  effect, so subtract logs instead of times);
* with few replicates the interval uses Student's t, not 1.96;
* the number of replicates comes from ``n > (t * s_D / d)^2``, with s_D the
  standard deviation of the paired differences and d the smallest effect we want
  to detect.

    summary = log_ratio_summary([-0.7, -0.6, -0.8, -0.5])
    summary["ratio"]            # ~0.52: the newer version takes ~48 % less time
    replicates_needed(sd_log=0.2, min_effect=0.10)   # instances needed to see 10 %
"""

from __future__ import annotations

import math
import statistics
from statistics import NormalDist

from pipeline.analysis.pilot_stats import t95


def version_key(version: str) -> tuple[int, ...]:
    """Sort key for a dotted version: ``"2.10.5" -> (2, 10, 5)``, so 2.9.10 < 2.10.5."""
    try:
        return tuple(int(part) for part in version.split("."))
    except ValueError as error:
        raise ValueError(f"version {version!r} is not dotted integers") from error


def mean_ci(values: list[float]) -> tuple[float, float, float]:
    """The mean and its 95 % Student-t confidence interval ``(mean, low, high)``.

    With fewer than two values the interval is undefined: low and high are NaN.
    """
    if not values:
        raise ValueError("no values given")
    mean = statistics.fmean(values)
    if len(values) < 2:
        return mean, math.nan, math.nan
    half = t95(len(values) - 1) * statistics.stdev(values) / math.sqrt(len(values))
    return mean, mean - half, mean + half


def log_ratio_summary(log_ratios: list[float]) -> dict[str, float]:
    """Summarise paired differences of log-times (new - old, one per instance).

    Returns the mean log-ratio with its t interval, and the same three numbers as
    time ratios (``exp``): ``ratio < 1`` means the newer version is faster. The
    interval contains ratio 1 exactly when it contains log-ratio 0, i.e. when the
    data do not show a difference.
    """
    mean, low, high = mean_ci(log_ratios)
    return {
        "n": len(log_ratios),
        "log_mean": mean, "log_low": low, "log_high": high,
        "ratio": math.exp(mean), "ratio_low": math.exp(low), "ratio_high": math.exp(high),
    }


def lag1_autocorrelation(values: list[float]) -> float:
    """Pearson correlation between ``values[i]`` and ``values[i+1]``.

    Near 0 for independent measurements; clearly positive when each run resembles
    the previous one (temporal dependence). NaN if there are fewer than 3 values
    or one of the two shifted series has no variance.
    """
    if len(values) < 3:
        return math.nan
    x, y = values[:-1], values[1:]
    sx, sy = statistics.pstdev(x), statistics.pstdev(y)
    if sx == 0 or sy == 0:
        return math.nan
    mx, my = statistics.fmean(x), statistics.fmean(y)
    covariance = statistics.fmean([(a - mx) * (b - my) for a, b in zip(x, y)])
    return covariance / (sx * sy)


def normal_qq(values: list[float]) -> tuple[list[float], list[float]]:
    """Points of a normal QQ-plot: ``(theoretical quantiles, sorted sample)``.

    Quantile i of n uses the plotting position (i - 0.5) / n. A straight line means
    the sample looks normal; curved tails mean skew or heavy tails.
    """
    if not values:
        raise ValueError("no values given")
    n = len(values)
    normal = NormalDist()
    theoretical = [normal.inv_cdf((i - 0.5) / n) for i in range(1, n + 1)]
    return theoretical, sorted(values)


def replicates_needed(sd_log: float, min_effect: float, maximum: int = 100_000) -> int:
    """How many replicates (instances) give a 95 % half-width below ``min_effect``.

    ``sd_log`` is the standard deviation of the paired log-time differences;
    ``min_effect`` is the smallest relative change worth seeing (0.10 for 10 %).
    Smallest n with ``t(n-1) * sd_log / sqrt(n) < ln(1 + min_effect)``.
    """
    if sd_log < 0 or min_effect <= 0:
        raise ValueError("sd_log must be >= 0 and min_effect > 0")
    target = math.log1p(min_effect)
    if sd_log == 0:
        return 2
    for n in range(2, maximum + 1):
        if t95(n - 1) * sd_log / math.sqrt(n) < target:
            return n
    return maximum


def detectable_ratio(sd_log: float, n: int) -> float:
    """The smallest time ratio (above 1) that ``n`` replicates can separate from 1.

    ``exp(t(n-1) * sd_log / sqrt(n))``. A change smaller than this is invisible
    with the current precision; report it instead of claiming "no difference".
    """
    if n < 2:
        return math.inf
    return math.exp(t95(n - 1) * sd_log / math.sqrt(n))

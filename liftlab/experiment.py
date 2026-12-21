"""Read an A/B test: check the randomisation, estimate effects, recommend a decision.

Every effect is treatment minus control, per customer randomised.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy import stats

BOOTSTRAP_BATCH = 50


@dataclass(frozen=True)
class SRMResult:
    statistic: float
    p_value: float
    passed: bool


@dataclass(frozen=True)
class Effect:
    estimate: float
    ci_low: float
    ci_high: float
    p_value: float


def srm_check(
    counts: Sequence[int], expected_ratios: Sequence[float], threshold: float = 0.001
) -> SRMResult:
    """Sample-ratio mismatch: do the arm sizes match the planned split?"""
    observed = np.asarray(counts, dtype=float)
    ratios = np.asarray(expected_ratios, dtype=float)
    result = stats.chisquare(observed, observed.sum() * ratios / ratios.sum())
    p_value = float(result.pvalue)
    return SRMResult(float(result.statistic), p_value, p_value >= threshold)


def _as_arms(treated: np.ndarray, control: np.ndarray, minimum: int):
    arms = np.asarray(treated, dtype=float), np.asarray(control, dtype=float)
    if min(len(arm) for arm in arms) < minimum:
        raise ValueError(f"Need at least {minimum} customer(s) in each arm")
    return arms


def proportion_effect(x_t: np.ndarray, x_c: np.ndarray, alpha: float = 0.05) -> Effect:
    """Difference between two rates (0/1 outcomes), with an unpooled normal interval."""
    x_t, x_c = _as_arms(x_t, x_c, minimum=1)
    n_t, n_c = len(x_t), len(x_c)
    p_t, p_c = x_t.mean(), x_c.mean()
    estimate = centre = p_t - p_c

    variance = p_t * (1 - p_t) / n_t + p_c * (1 - p_c) / n_c
    if variance == 0:
        # Both rates are exactly 0 or 1, so the usual formula claims perfect certainty.
        # Agresti-Caffo adds one success and one failure per arm to get an honest interval.
        p_t, p_c = (x_t.sum() + 1) / (n_t + 2), (x_c.sum() + 1) / (n_c + 2)
        variance = p_t * (1 - p_t) / (n_t + 2) + p_c * (1 - p_c) / (n_c + 2)
        centre = p_t - p_c

    se = np.sqrt(variance)
    margin = stats.norm.ppf(1 - alpha / 2) * se
    p_value = 2 * stats.norm.sf(abs(centre) / se)
    return Effect(float(estimate), float(centre - margin), float(centre + margin), float(p_value))


def welch_effect(y_t: np.ndarray, y_c: np.ndarray, alpha: float = 0.05) -> Effect:
    """Difference between two means, without assuming equal variances."""
    y_t, y_c = _as_arms(y_t, y_c, minimum=2)
    estimate = float(y_t.mean() - y_c.mean())
    if y_t.var() == 0 and y_c.var() == 0:
        return Effect(estimate, estimate, estimate, 1.0)

    result = stats.ttest_ind(y_t, y_c, equal_var=False)
    interval = result.confidence_interval(1 - alpha)
    return Effect(estimate, float(interval.low), float(interval.high), float(result.pvalue))


def bootstrap_ci(
    y_t: np.ndarray, y_c: np.ndarray, n_boot: int = 2000, alpha: float = 0.05, seed: int = 42
) -> tuple[float, float]:
    """Percentile interval for the difference in means; suits skewed data such as spend."""
    y_t, y_c = _as_arms(y_t, y_c, minimum=1)
    rng = np.random.default_rng(seed)

    def resampled_means(values: np.ndarray, size: int) -> np.ndarray:
        return values[rng.integers(0, len(values), size=(size, len(values)))].mean(axis=1)

    # Work in batches: all resamples at once would need gigabytes for large arms.
    differences = []
    for start in range(0, n_boot, BOOTSTRAP_BATCH):
        size = min(BOOTSTRAP_BATCH, n_boot - start)
        differences.append(resampled_means(y_t, size) - resampled_means(y_c, size))
    low, high = np.quantile(np.concatenate(differences), [alpha / 2, 1 - alpha / 2])
    return float(low), float(high)


def recommend(srm: SRMResult, effect: Effect) -> str:
    """Turn one effect into a decision. A broken randomisation overrides everything."""
    if not srm.passed:
        return "Stop: randomisation is broken (SRM failed)."
    if effect.ci_low > 0:
        return "Ship: the effect is positive and its 95% CI excludes zero."
    if effect.ci_high < 0:
        return "Don't ship: the effect is negative and its 95% CI excludes zero."
    return "Keep running: the 95% CI includes zero."

"""Read an A/B test: check the randomisation, estimate effects, recommend a decision.

Every effect is treatment minus control, per customer randomised.
"""

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

BOOTSTRAP_BATCH = 50
SIGNIFICANCE = 0.05
SMALL_COUNT = 10  # below this many successes or failures, the normal formula is unreliable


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


@dataclass(frozen=True)
class CupedResult:
    effect: Effect
    variance_reduction: float
    theta: float
    note: str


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
    """Difference between two rates (0/1 outcomes), with an unpooled normal interval.

    With few successes or failures the p-value comes from Fisher's exact test instead. The
    interval can then exclude zero while p is above 0.05; recommend() treats that as unclear.
    """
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
    counts = np.array([[x_t.sum(), n_t - x_t.sum()], [x_c.sum(), n_c - x_c.sum()]])
    if counts.min() < SMALL_COUNT:
        p_value = stats.fisher_exact(counts.round().astype(int)).pvalue
    low, high = max(centre - margin, -1), min(centre + margin, 1)
    return Effect(float(estimate), float(low), float(high), float(p_value))


def welch_effect(y_t: np.ndarray, y_c: np.ndarray, alpha: float = 0.05) -> Effect:
    """Difference between two means, without assuming equal variances."""
    y_t, y_c = _as_arms(y_t, y_c, minimum=2)
    estimate = float(y_t.mean() - y_c.mean())
    if y_t.var() == 0 and y_c.var() == 0:
        return Effect(estimate, estimate, estimate, 1.0)

    result = stats.ttest_ind(y_t, y_c, equal_var=False)
    interval = result.confidence_interval(1 - alpha)
    return Effect(estimate, float(interval.low), float(interval.high), float(result.pvalue))


def cuped(y: np.ndarray, x: np.ndarray, treat: np.ndarray, alpha: float = 0.05) -> CupedResult:
    """Welch effect after removing the part of y explained by pre-experiment behaviour x.

    x must be measured before the experiment. Otherwise the treatment could change x, and
    the adjustment would remove part of the real effect.
    """
    y, x = np.asarray(y, dtype=float), np.asarray(x, dtype=float)
    treat = np.asarray(treat, dtype=bool)
    if not len(y) == len(x) == len(treat):
        raise ValueError("y, x and treat must have the same length")

    note = ""
    if np.isnan(x).any():
        note = "Not adjusted: the pre-experiment metric has missing values."
    elif np.ptp(x) == 0:
        note = "Not adjusted: the pre-experiment metric is constant."
    elif np.ptp(y) == 0:
        note = "Not adjusted: the outcome is constant."
    if note:
        return CupedResult(welch_effect(y[treat], y[~treat], alpha), 0.0, 0.0, note)

    centred = x - x.mean()
    theta = float(centred @ (y - y.mean()) / (centred @ centred))
    adjusted = y - theta * centred
    reduction = float(1 - adjusted.var() / y.var())
    return CupedResult(welch_effect(adjusted[treat], adjusted[~treat], alpha), reduction, theta, "")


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


def clear_direction(effect: Effect) -> int:
    """1 for a clear increase, -1 for a clear decrease, 0 if the data cannot tell.

    Clear means that the interval and the p-value agree. They can disagree when there are very
    few customers or no variation, and then neither should be trusted.
    """
    if not effect.p_value < SIGNIFICANCE:
        return 0
    return int(effect.ci_low > 0) - int(effect.ci_high < 0)


def recommend(srm: SRMResult, effect: Effect) -> str:
    """Turn one effect into a decision. A broken randomisation overrides everything."""
    if not srm.passed:
        return "Stop: randomisation is broken (SRM failed)."
    direction = clear_direction(effect)
    if direction > 0:
        return "Ship: the effect is positive and its 95% CI excludes zero."
    if direction < 0:
        return "Don't ship: the effect is negative and its 95% CI excludes zero."
    if effect.ci_low <= 0 <= effect.ci_high:
        return "Keep running: the 95% CI includes zero."
    return "Keep running: there is not enough information to decide."


def bh_correct(p_values: Sequence[float], alpha: float = 0.05) -> tuple[np.ndarray, np.ndarray]:
    """Benjamini-Hochberg correction. Returns (adjusted p-values, significant?)."""
    p_values = np.asarray(p_values, dtype=float)
    adjusted = np.full(len(p_values), np.nan)
    reject = np.zeros(len(p_values), dtype=bool)
    tested = ~np.isnan(p_values)
    if tested.any():
        reject[tested], adjusted[tested], _, _ = multipletests(
            p_values[tested], alpha=alpha, method="fdr_bh"
        )
    return adjusted, reject


def segment_effects(
    df: pd.DataFrame, segment_col: str, treat_arm: str, metric: str
) -> pd.DataFrame:
    """Effect of one arm vs control inside each segment, corrected across the segments."""
    effect_of = proportion_effect if df[metric].isin([0, 1]).all() else welch_effect

    rows = []
    for segment, group in df.groupby(segment_col):
        treated = group.loc[group["arm"] == treat_arm, metric].to_numpy()
        control = group.loc[group["arm"] == "control", metric].to_numpy()
        if min(len(treated), len(control)) < 2:
            effect, note = Effect(np.nan, np.nan, np.nan, np.nan), "insufficient data"
        else:
            effect, note = effect_of(treated, control), ""
        rows.append(
            {
                "segment": segment,
                "n_t": len(treated),
                "n_c": len(control),
                "estimate": effect.estimate,
                "ci_low": effect.ci_low,
                "ci_high": effect.ci_high,
                "p_value": effect.p_value,
                "note": note,
            }
        )

    result = pd.DataFrame(rows)
    result["p_adj"], result["significant"] = bh_correct(result["p_value"])
    return result[[c for c in result if c != "note"] + ["note"]]


def simulate_aa(
    n_sims: int = 10_000,
    n_per_arm: int = 10000,
    base_rate: float = 0.1,
    alpha: float = 0.05,
    seed: int = 42,
) -> float:
    """Share of simulated tests with no real effect that still come out significant."""
    rng = np.random.default_rng(seed)
    false_alarms = 0
    for _ in range(n_sims):
        arm_a, arm_b = rng.random((2, n_per_arm)) < base_rate
        false_alarms += proportion_effect(arm_a, arm_b).p_value < alpha
    return false_alarms / n_sims

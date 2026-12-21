"""Plan an A/B test before running it: how many customers, and for how many days."""

import math

from scipy import optimize, stats


def _customers_for_rates(baseline: float, mde_abs: float, alpha: float, power: float) -> float:
    target, pooled = baseline + mde_abs, baseline + mde_abs / 2
    no_effect_sd = math.sqrt(2 * pooled * (1 - pooled))
    effect_sd = math.sqrt(baseline * (1 - baseline) + target * (1 - target))
    z_alpha, z_power = stats.norm.ppf(1 - alpha / 2), stats.norm.ppf(power)
    return ((z_alpha * no_effect_sd + z_power * effect_sd) / mde_abs) ** 2


def sample_size_proportions(
    baseline: float, mde_abs: float, alpha: float = 0.05, power: float = 0.8
) -> int:
    """Customers per arm needed to detect an absolute change of mde_abs in a rate."""
    if not 0 < baseline < 1:
        raise ValueError("baseline must be between 0 and 1")
    if mde_abs == 0 or not 0 <= baseline + mde_abs <= 1:
        raise ValueError("mde_abs must be non-zero and keep the rate between 0 and 1")
    return math.ceil(_customers_for_rates(baseline, mde_abs, alpha, power))


def sample_size_means(sd: float, mde_abs: float, alpha: float = 0.05, power: float = 0.8) -> int:
    """Customers per arm needed to detect an absolute change of mde_abs in an average."""
    if sd <= 0 or mde_abs == 0:
        raise ValueError("sd must be positive and mde_abs must be non-zero")
    z_total = stats.norm.ppf(1 - alpha / 2) + stats.norm.ppf(power)
    return math.ceil(2 * (z_total * sd / mde_abs) ** 2)


def mde_proportions(
    baseline: float, n_per_arm: int, alpha: float = 0.05, power: float = 0.8
) -> float:
    """Smallest absolute increase in a rate that n_per_arm customers can reliably detect."""
    if not 0 < baseline < 1:
        raise ValueError("baseline must be between 0 and 1")
    largest = 1 - baseline
    if _customers_for_rates(baseline, largest, alpha, power) > n_per_arm:
        raise ValueError("n_per_arm is too small to detect any increase")
    return float(
        optimize.brentq(
            lambda mde: _customers_for_rates(baseline, mde, alpha, power) - n_per_arm,
            largest * 1e-9,
            largest,
        )
    )


def sample_size_with_cuped(n: int, variance_reduction: float) -> int:
    """Customers per arm once CUPED removes this share of the variance."""
    if not 0 <= variance_reduction < 1:
        raise ValueError("variance_reduction must be at least 0 and below 1")
    return math.ceil(round(n * (1 - variance_reduction), 6))


def days_needed(n_per_arm: int, n_arms: int, daily_traffic: int) -> int:
    """Whole days needed to enrol every arm."""
    if daily_traffic <= 0:
        raise ValueError("daily_traffic must be positive")
    return math.ceil(n_per_arm * n_arms / daily_traffic)

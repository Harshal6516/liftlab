"""Peeking: what goes wrong when a test is checked daily, and stopping limits that fix it."""

from dataclasses import dataclass

import numpy as np
from scipy import optimize, stats

INTEGRATION_POINTS = 400


@dataclass(frozen=True)
class PeekingResult:
    fixed_fpr: float  # test once, on the last day
    naive_fpr: float  # stop on the first day with p < alpha
    obf_fpr: float  # stop on the first day past the O'Brien-Fleming limit
    naive_by_day: np.ndarray  # share of tests stopped by the end of each day
    obf_by_day: np.ndarray


def obf_boundaries(n_looks: int = 14, alpha: float = 0.05) -> np.ndarray:
    """Two-sided z limits for equally spaced looks (Lan-DeMets O'Brien-Fleming spending).

    The limits share out the false-positive budget alpha over the looks, spending almost none
    of it early. They are computed by numerical integration rather than simulation: the first
    of 14 looks may spend about 1 in 10^16, far too rare to simulate.
    """
    if n_looks < 1:
        raise ValueError("n_looks must be at least 1")
    looks = np.arange(1, n_looks + 1)
    # The standard tables apply the spending rule to each side separately, at alpha / 2.
    per_side = 2 * stats.norm.sf(stats.norm.ppf(1 - alpha / 4) * np.sqrt(n_looks / looks))
    spent = 2 * per_side
    budgets = np.diff(spent, prepend=0)
    nodes, weights = np.polynomial.legendre.leggauss(INTEGRATION_POINTS)

    # Follow the running sum S_k = Z_k * sqrt(k) of tests that have not stopped yet.
    # `position` are integration points for S, `mass` the probability sitting at each one.
    position, mass = np.array([0.0]), np.array([1.0])
    boundaries = []
    for look, budget in zip(looks, budgets, strict=True):

        def excess(limit, position=position, mass=mass, budget=budget):
            tails = stats.norm.sf(limit - position) + stats.norm.sf(limit + position)
            return mass @ tails / budget - 1

        limit = optimize.brentq(excess, 0, 10 * np.sqrt(look) + 10)
        boundaries.append(limit / np.sqrt(look))

        new_position = limit * nodes
        density = stats.norm.pdf(new_position[:, None] - position) @ mass
        position, mass = new_position, limit * weights * density
    return np.array(boundaries)


def peeking_study(
    n_sims: int = 10_000,
    n_days: int = 14,
    users_per_day: int = 1000,
    base_rate: float = 0.1,
    alpha: float = 0.05,
    seed: int = 42,
) -> PeekingResult:
    """Simulate tests with no real effect under three stopping rules.

    users_per_day is the number of new customers in each arm. All rules see the same data.
    """
    rng = np.random.default_rng(seed)
    daily = rng.binomial(users_per_day, base_rate, size=(2, n_sims, n_days))
    customers = users_per_day * np.arange(1, n_days + 1)
    rate_a, rate_b = daily.cumsum(axis=2) / customers

    se = np.sqrt((rate_a * (1 - rate_a) + rate_b * (1 - rate_b)) / customers)
    z = np.abs(np.divide(rate_a - rate_b, se, out=np.zeros_like(se), where=se > 0))

    critical = stats.norm.ppf(1 - alpha / 2)
    naive_by_day = np.logical_or.accumulate(z >= critical, axis=1).mean(axis=0)
    obf_by_day = np.logical_or.accumulate(z >= obf_boundaries(n_days, alpha), axis=1).mean(axis=0)
    return PeekingResult(
        fixed_fpr=float((z[:, -1] >= critical).mean()),
        naive_fpr=float(naive_by_day[-1]),
        obf_fpr=float(obf_by_day[-1]),
        naive_by_day=naive_by_day,
        obf_by_day=obf_by_day,
    )

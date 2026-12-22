"""Campaign profit: with a fixed budget, which customers are worth contacting?"""

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

STRATEGIES = ("uplift", "likely_buyers", "everyone", "random")


@dataclass(frozen=True)
class ProfitResult:
    strategy: str
    n_targeted: int
    spend: float
    incremental_conversions: float
    profit_mean: float  # best estimate, from the original customers
    profit_low: float  # 95% range, from resampled customers
    profit_high: float


def _customers_contacted(
    n: int, budget: float, cost_per_contact: float, margin: float, strategy: str
) -> int:
    if strategy not in STRATEGIES:
        raise ValueError(f"strategy must be one of {', '.join(STRATEGIES)}")
    # Written as "not >" so that missing values (NaN) are rejected too.
    if not cost_per_contact > 0:
        raise ValueError("cost_per_contact must be above 0")
    if not margin > 0:
        raise ValueError("margin must be above 0")
    if not budget >= cost_per_contact:
        raise ValueError("budget must cover at least one contact")
    if strategy == "everyone":
        return n
    return math.floor(min(n, budget / cost_per_contact + 1e-9))


def _incremental_conversions(
    scores: np.ndarray, treated: np.ndarray, y: np.ndarray, k: int, strategy: str
) -> float:
    """Extra conversions from contacting k customers; NaN if either arm is missing."""
    if strategy in ("uplift", "likely_buyers"):
        top = np.argsort(-scores, kind="stable")[:k]
        treated, y = treated[top], y[top]
    # A random choice of k customers gets the average effect of the whole group. Using that
    # directly avoids judging the strategy by one lucky or unlucky draw.
    if treated.all() or not treated.any():
        return math.nan
    return float((y[treated].mean() - y[~treated].mean()) * k)


def _as_arrays(scores, treatment01, y) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return np.asarray(scores, dtype=float), np.asarray(treatment01) == 1, np.asarray(y, float)


def profit_draws(
    scores: np.ndarray,
    treatment01: np.ndarray,
    y: np.ndarray,
    budget: float,
    cost_per_contact: float,
    margin: float,
    strategy: str,
    n_boot: int = 200,
    seed: int = 42,
) -> np.ndarray:
    """Profit on resampled customers. The same seed gives every strategy the same resamples,
    so two strategies can be compared by subtracting their draws."""
    scores, treated, y = _as_arrays(scores, treatment01, y)
    k = _customers_contacted(len(y), budget, cost_per_contact, margin, strategy)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(n_boot):
        rows = rng.integers(0, len(y), len(y))
        extra = _incremental_conversions(scores[rows], treated[rows], y[rows], k, strategy)
        draws.append(extra * margin - k * cost_per_contact)
    return np.array(draws)


def campaign_profit(
    scores: np.ndarray,
    treatment01: np.ndarray,
    y: np.ndarray,
    budget: float,
    cost_per_contact: float,
    margin: float,
    strategy: str,
    n_boot: int = 200,
    seed: int = 42,
) -> ProfitResult:
    """Profit from contacting the best customers the budget allows.

    Compares contacted customers who were randomly treated with those who were not, so sales
    that would have happened anyway earn nothing. "everyone" ignores the budget.
    """
    arrays = _as_arrays(scores, treatment01, y)
    k = _customers_contacted(len(arrays[0]), budget, cost_per_contact, margin, strategy)
    extra = _incremental_conversions(*arrays, k, strategy)
    if math.isnan(extra):
        raise ValueError("too few customers contacted to estimate the effect; raise the budget")

    draws = profit_draws(*arrays, budget, cost_per_contact, margin, strategy, n_boot, seed)
    draws = draws[~np.isnan(draws)]
    low, high = np.quantile(draws, [0.025, 0.975]) if len(draws) else (math.nan, math.nan)
    return ProfitResult(
        strategy=strategy,
        n_targeted=k,
        spend=k * cost_per_contact,
        incremental_conversions=extra,
        profit_mean=extra * margin - k * cost_per_contact,
        profit_low=float(low),
        profit_high=float(high),
    )


def strategy_scores(df: pd.DataFrame, strategy: str) -> np.ndarray:
    """The ranking a strategy uses; "everyone" and "random" do not rank customers."""
    return df[strategy].to_numpy() if strategy in df else np.zeros(len(df))


def compare_strategies(
    df: pd.DataFrame, budget: float, cost_per_contact: float, margin: float, n_boot: int = 200
) -> list[ProfitResult]:
    """Profit for all four strategies. df comes from email_campaign."""
    return [
        campaign_profit(
            strategy_scores(df, strategy),
            df["treated"],
            df["conversion"],
            budget,
            cost_per_contact,
            margin,
            strategy,
            n_boot,
        )
        for strategy in STRATEGIES
    ]


def email_campaign(saved: pd.DataFrame, email: str) -> pd.DataFrame:
    """Test customers for one email vs none, from artifacts/hillstrom_test_scores.parquet."""
    rows = saved[saved["arm"].isin([email, "control"])]
    return pd.DataFrame(
        {
            "treated": (rows["arm"] == email).astype(int),
            "conversion": rows["conversion"],
            "uplift": rows[f"conversion_x_{email}"],
            "likely_buyers": rows[f"conversion_response_{email}"],
        }
    ).reset_index(drop=True)

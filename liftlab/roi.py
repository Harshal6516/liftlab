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


# Large campaigns (Criteo: 4.2 million test users) are summarised first. Customers are ranked
# and cut into equal bins, and only four counts per bin are kept.
BIN_COUNTS = ["treated", "control", "treated_conversions", "control_conversions"]


def score_bins(
    scores: np.ndarray, treatment01: np.ndarray, y: np.ndarray, n_bins: int = 1000
) -> pd.DataFrame:
    """Count customers and conversions per arm in equal bins, best scores first."""
    scores, treated, y = _as_arrays(scores, treatment01, y)
    order = np.argsort(-scores, kind="stable")
    treated, y = treated[order], y[order]
    bins = np.arange(len(y)) * n_bins // len(y)
    counts = [treated, ~treated, treated * y, ~treated * y]
    return pd.DataFrame(
        {"bin": np.arange(n_bins)}
        | {
            name: np.bincount(bins, weights=values, minlength=n_bins).astype(int)
            for name, values in zip(BIN_COUNTS, counts, strict=True)
        }
    )


def campaign_bins(df: pd.DataFrame, n_bins: int = 1000) -> pd.DataFrame:
    """Bins for both rankings, from the same columns email_campaign returns."""
    return pd.concat(
        [
            score_bins(df[strategy], df["treated"], df["conversion"], n_bins).assign(
                strategy=strategy
            )
            for strategy in ("uplift", "likely_buyers")
        ],
        ignore_index=True,
    )


def _top_share_effect(counts: np.ndarray, share: float) -> np.ndarray:
    """Effect among the best `share` of customers. counts has shape (..., bins, 4)."""
    position = share * counts.shape[-2]
    # Whole bins count fully; the bin where the budget runs out counts in part.
    weight = np.clip(position - np.arange(counts.shape[-2]), 0, 1)
    n_t, n_c, y_t, y_c = np.moveaxis(np.einsum("...bc,b->...c", counts, weight), -1, 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return y_t / n_t - y_c / n_c


def compare_binned_strategies(
    bins: pd.DataFrame,
    audience: int,
    budget: float,
    cost_per_contact: float,
    margin: float,
    n_boot: int = 1000,
    seed: int = 42,
) -> list[ProfitResult]:
    """Profit for all four strategies when contacting an audience like the binned customers."""
    results = []
    for strategy in STRATEGIES:
        k = _customers_contacted(audience, budget, cost_per_contact, margin, strategy)
        ranking = strategy if strategy in ("uplift", "likely_buyers") else "uplift"
        share = k / audience if strategy == ranking else 1.0
        counts = bins.loc[bins["strategy"] == ranking, BIN_COUNTS].to_numpy(float)
        effect = float(_top_share_effect(counts, share))
        if not math.isfinite(effect):
            raise ValueError("too few customers contacted to estimate the effect; raise the budget")

        # Resample customers: converted and not converted are independent Poisson counts.
        rng = np.random.default_rng(seed)
        converted = rng.poisson(counts[:, 2:], (n_boot, len(counts), 2))
        others = rng.poisson(counts[:, :2] - counts[:, 2:], (n_boot, len(counts), 2))
        draws = _top_share_effect(np.concatenate([converted + others, converted], axis=2), share)
        low, high = np.nanquantile(draws[np.isfinite(draws)], [0.025, 0.975])

        cost = k * cost_per_contact
        results.append(
            ProfitResult(
                strategy=strategy,
                n_targeted=k,
                spend=cost,
                incremental_conversions=effect * k,
                profit_mean=effect * k * margin - cost,
                profit_low=float(low * k * margin - cost),
                profit_high=float(high * k * margin - cost),
            )
        )
    return results


def gain_curve(bins: pd.DataFrame) -> pd.DataFrame:
    """Extra conversions per 1,000 customers in the audience as more of them are contacted."""
    rows = []
    for strategy, group in bins.groupby("strategy", sort=False):
        counts = group[BIN_COUNTS].to_numpy(float)
        rows.append({"strategy": strategy, "share": 0.0, "gain_per_1000": 0.0})
        for share in np.linspace(0, 1, 101)[1:]:
            effect = float(_top_share_effect(counts, share))
            rows.append(
                {"strategy": strategy, "share": share, "gain_per_1000": 1000 * share * effect}
            )
    return pd.DataFrame(rows)

"""Load the Criteo uplift data (13.9 million users) with Polars."""

from pathlib import Path

import polars as pl

FEATURES = [f"f{i}" for i in range(12)]
OUTCOMES = ["visit", "conversion"]


def load_criteo(path: Path, sample_n: int | None = None, seed: int = 42) -> pl.DataFrame:
    """Read the features, treatment and outcomes, optionally as a stratified sample.

    `exposure` is deliberately left out. It is measured after treatment, so it leaks the answer.
    """
    types = dict.fromkeys(FEATURES, pl.Float32) | dict.fromkeys(["treatment", *OUTCOMES], pl.Int8)
    df = (
        pl.scan_csv(path)
        .select(pl.col(name).cast(dtype) for name, dtype in types.items())
        .collect(engine="streaming")
    )
    if sample_n is None or sample_n >= len(df):
        return df

    # Keep the same share of every treatment-conversion group, so rare conversions survive.
    strata = ["treatment", "conversion"]
    order = pl.int_range(pl.len()).shuffle(seed=seed).over(strata)
    # Multiply by a fraction: length x sample_n overflows the 32-bit lengths Polars uses.
    group_size = (pl.len().over(strata) * (sample_n / len(df))).round()
    return df.filter(order < group_size)

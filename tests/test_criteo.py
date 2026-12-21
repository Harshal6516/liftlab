import numpy as np
import polars as pl
import pytest

from liftlab.criteo import FEATURES, load_criteo

N = 1000


@pytest.fixture
def criteo_csv(tmp_path):
    rng = np.random.default_rng(42)
    treatment = (rng.random(N) < 0.85).astype(int)
    conversion = (rng.random(N) < 0.05).astype(int)
    columns = {name: rng.normal(size=N) for name in FEATURES}
    columns |= {
        "treatment": treatment,
        "conversion": conversion,
        "visit": np.maximum(conversion, (rng.random(N) < 0.1).astype(int)),
        "exposure": treatment,
    }
    path = tmp_path / "criteo.csv"
    pl.DataFrame(columns).write_csv(path)
    return path


@pytest.mark.parametrize("sample_n", [None, 500])
def test_load_criteo_never_returns_exposure(criteo_csv, sample_n):
    df = load_criteo(criteo_csv, sample_n=sample_n)

    assert "exposure" not in df.columns
    assert df.columns == [*FEATURES, "treatment", "visit", "conversion"]


def test_load_criteo_reads_every_row(criteo_csv):
    assert len(load_criteo(criteo_csv)) == N


def test_load_criteo_stratified_keeps_rates(criteo_csv):
    full, sample = load_criteo(criteo_csv), load_criteo(criteo_csv, sample_n=400)

    assert len(sample) == pytest.approx(400, abs=2)
    for column in ("treatment", "conversion"):
        assert sample[column].mean() == pytest.approx(full[column].mean(), abs=0.01)


def test_load_criteo_sample_is_seeded(criteo_csv):
    first = load_criteo(criteo_csv, sample_n=400, seed=1)

    assert first.equals(load_criteo(criteo_csv, sample_n=400, seed=1))
    assert not first.equals(load_criteo(criteo_csv, sample_n=400, seed=2))


def test_load_criteo_sample_larger_than_data_keeps_everything(criteo_csv):
    assert len(load_criteo(criteo_csv, sample_n=5000)) == N


def test_load_criteo_large_sample_does_not_overflow(tmp_path):
    """Group size x sample size exceeds 32 bits here, as it does on the real 13.9M rows."""
    n = 100_000
    path = tmp_path / "large.csv"
    columns = dict.fromkeys(FEATURES, pl.lit(0.5))
    columns |= {"visit": pl.lit(0), "conversion": pl.lit(0), "exposure": pl.lit(0)}
    treatment = pl.DataFrame({"treatment": (np.arange(n) % 20 != 0).astype(int)})
    treatment.with_columns(**columns).write_csv(path)

    sample = load_criteo(path, sample_n=60_000)

    assert len(sample) == 60_000
    assert sample["treatment"].mean() == pytest.approx(0.95)

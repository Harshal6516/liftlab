from pathlib import Path

import pandas as pd
import pytest

from liftlab.metrics import arm_metrics, connect, segment_metrics

FIXTURE = Path(__file__).parent / "fixtures" / "hillstrom_small.csv"
ARMS = {"Mens E-Mail": "mens", "Womens E-Mail": "womens", "No E-Mail": "control"}
METRICS = {
    "n": ("visit", "size"),
    "visit_rate": ("visit", "mean"),
    "conversion_rate": ("conversion", "mean"),
    "spend_mean": ("spend", "mean"),
}


@pytest.fixture
def con():
    with connect(FIXTURE) as connection:
        yield connection


@pytest.fixture
def raw():
    df = pd.read_csv(FIXTURE)
    return df.assign(arm=df["segment"].map(ARMS))


def test_arm_metrics_match_pandas(con, raw):
    expected = raw.groupby("arm", as_index=False).agg(**METRICS)

    actual = arm_metrics(con)

    assert list(actual.columns) == ["arm", "n", "visit_rate", "conversion_rate", "spend_mean"]
    pd.testing.assert_frame_equal(
        actual.sort_values("arm", ignore_index=True),
        expected,
        check_dtype=False,
        atol=1e-12,
        rtol=0,
    )


@pytest.mark.parametrize(
    "column", ["history_segment", "zip_code", "channel", "newbie", "mens", "womens"]
)
def test_segment_metrics_match_pandas(con, raw, column):
    expected = (
        raw.assign(segment=raw[column].astype(str))
        .groupby(["segment", "arm"], as_index=False)
        .agg(**METRICS)
    )

    actual = segment_metrics(con, column)

    assert list(actual.columns) == ["segment", *["arm", *METRICS]]
    pd.testing.assert_frame_equal(
        actual.sort_values(["segment", "arm"], ignore_index=True),
        expected,
        check_dtype=False,
        atol=1e-12,
        rtol=0,
    )


def test_segment_metrics_rejects_unknown_column(con):
    with pytest.raises(ValueError, match="segment_col"):
        segment_metrics(con, "spend; DROP")


def test_connect_rejects_unknown_arm(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text(FIXTURE.read_text().replace("Womens E-Mail", "Kids E-Mail"))

    with pytest.raises(ValueError, match="Kids E-Mail"):
        connect(bad)

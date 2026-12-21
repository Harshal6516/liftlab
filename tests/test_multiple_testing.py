import numpy as np
import pandas as pd
import pytest

from liftlab.experiment import bh_correct, proportion_effect, segment_effects, welch_effect

COLUMNS = [
    "segment",
    "n_t",
    "n_c",
    "estimate",
    "ci_low",
    "ci_high",
    "p_value",
    "p_adj",
    "significant",
    "note",
]


def customers(segment: str, arm: str, conversions: int, n: int) -> pd.DataFrame:
    converted = np.r_[np.ones(conversions, dtype=int), np.zeros(n - conversions, dtype=int)]
    return pd.DataFrame(
        {"channel": segment, "arm": arm, "conversion": converted, "spend": converted * 20.0}
    )


@pytest.fixture
def data():
    return pd.concat(
        [
            customers("A", "mens", 60, 200),
            customers("A", "control", 20, 200),
            customers("B", "control", 10, 100),
            customers("C", "mens", 21, 200),
            customers("C", "control", 20, 200),
            customers("A", "womens", 200, 200),  # another email must not leak in
        ],
        ignore_index=True,
    )


def test_bh_known_values():
    adjusted, reject = bh_correct([0.01, 0.04, 0.03, 0.20])

    np.testing.assert_allclose(adjusted, [0.04, 0.0533, 0.0533, 0.20], atol=1e-3)
    assert reject.tolist() == [True, False, False, False]


def test_bh_nan_not_significant():
    adjusted, reject = bh_correct([0.001, np.nan])

    # The missing test does not count as one of the tests performed.
    assert adjusted[0] == pytest.approx(0.001)
    assert np.isnan(adjusted[1])
    assert reject.tolist() == [True, False]


@pytest.mark.parametrize("p_values", [[], [np.nan, np.nan]])
def test_bh_with_nothing_to_test(p_values):
    adjusted, reject = bh_correct(p_values)

    assert len(adjusted) == len(reject) == len(p_values)
    assert not reject.any()


def test_segment_effects_match_single_segment(data):
    result = segment_effects(data, "channel", "mens", "conversion").set_index("segment")
    a = data[data["channel"] == "A"]
    expected = proportion_effect(
        a.loc[a["arm"] == "mens", "conversion"], a.loc[a["arm"] == "control", "conversion"]
    )

    assert [result.index.name, *result.columns] == COLUMNS
    assert (result.loc["A", "n_t"], result.loc["A", "n_c"]) == (200, 200)
    assert result.loc["A", "estimate"] == pytest.approx(expected.estimate)
    assert result.loc["A", "ci_low"] == pytest.approx(expected.ci_low)
    assert result.loc["A", "p_adj"] == pytest.approx(2 * expected.p_value)
    assert result["significant"].tolist() == [True, False, False]


def test_segment_effects_use_welch_for_spend(data):
    result = segment_effects(data, "channel", "mens", "spend").set_index("segment")
    a = data[data["channel"] == "A"]
    expected = welch_effect(
        a.loc[a["arm"] == "mens", "spend"], a.loc[a["arm"] == "control", "spend"]
    )

    assert result.loc["A", "ci_low"] == pytest.approx(expected.ci_low)


def test_segment_missing_arm_marked(data):
    row = segment_effects(data, "channel", "mens", "conversion").set_index("segment").loc["B"]

    assert row["note"] == "insufficient data"
    assert (row["n_t"], row["n_c"]) == (0, 100)
    assert row[["estimate", "ci_low", "ci_high", "p_value", "p_adj"]].isna().all()
    assert not row["significant"]

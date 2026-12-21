import numpy as np
import pytest

from liftlab.sequential import obf_boundaries, peeking_study


@pytest.mark.parametrize(
    ("n_looks", "published"),
    [
        (1, [1.960]),
        (2, [2.963, 1.969]),
        (5, [4.877, 3.357, 2.680, 2.290, 2.031]),
    ],
)
def test_obf_boundaries_match_published_tables(n_looks, published):
    """Lan-DeMets O'Brien-Fleming boundaries for a two-sided 5% test."""
    np.testing.assert_allclose(obf_boundaries(n_looks), published, atol=0.002)


def test_obf_boundaries_decrease_and_final_near_fixed():
    boundaries = obf_boundaries(14)

    assert len(boundaries) == 14
    assert (np.diff(boundaries) < 0).all()
    assert boundaries[0] > 4
    assert 1.95 <= boundaries[-1] <= 2.11


def test_obf_boundaries_spend_exactly_alpha():
    """Independent check on simulated z-paths: 14 looks together raise 5% false alarms."""
    steps = np.random.default_rng(7).normal(size=(200_000, 14))
    z = np.abs(steps.cumsum(axis=1) / np.sqrt(np.arange(1, 15)))

    assert (z >= obf_boundaries(14)).any(axis=1).mean() == pytest.approx(0.05, abs=0.002)


def test_obf_boundaries_need_a_look():
    with pytest.raises(ValueError, match="n_looks"):
        obf_boundaries(0)


def test_peeking_inflates_and_obf_controls():
    result = peeking_study()

    assert result.naive_fpr > 0.15
    assert 0.03 <= result.obf_fpr <= 0.07
    assert 0.03 <= result.fixed_fpr <= 0.07


def test_false_positives_accumulate_by_day():
    result = peeking_study(n_sims=2000)

    for by_day, final in [
        (result.naive_by_day, result.naive_fpr),
        (result.obf_by_day, result.obf_fpr),
    ]:
        assert len(by_day) == 14
        assert (np.diff(by_day) >= 0).all()
        assert by_day[-1] == final


def test_one_look_means_no_peeking():
    result = peeking_study(n_sims=2000, n_days=1)

    assert result.naive_fpr == result.fixed_fpr == result.obf_fpr


def test_peeking_study_is_reproducible():
    assert peeking_study(n_sims=500, seed=1).naive_fpr == peeking_study(500, seed=1).naive_fpr

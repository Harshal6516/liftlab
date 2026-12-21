import pytest

from liftlab.experiment import simulate_aa


@pytest.mark.slow
def test_aa_false_positive_rate():
    """With no real effect, a 95% test should cry wolf about 5% of the time.

    10,000 simulations, because 1,000 are too noisy: a correct engine would land outside
    4-6% about 1 time in 8. With 10,000 that is about 5 in a million.
    """
    assert 0.04 <= simulate_aa() <= 0.06


def test_aa_rate_follows_alpha():
    strict = simulate_aa(n_sims=200, n_per_arm=1000, alpha=0.001)
    loose = simulate_aa(n_sims=200, n_per_arm=1000, alpha=0.5)

    assert strict < 0.05
    assert 0.35 < loose < 0.65

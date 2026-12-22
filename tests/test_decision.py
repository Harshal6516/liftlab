import pytest

from liftlab.decision import HILLSTROM_METRICS, MetricSpec, decide
from liftlab.experiment import Effect, SRMResult, recommend

HEALTHY = SRMResult(0.0, 1.0, True)
BROKEN = SRMResult(50.0, 0.0, False)
WIN = Effect(0.02, 0.01, 0.03, 0.001)
FLAT = Effect(0.001, -0.01, 0.012, 0.8)
LOSS = Effect(-0.03, -0.05, -0.01, 0.001)
SPEND = MetricSpec("spend", "guardrail", "increase")
UNSUBSCRIBES = MetricSpec("unsubscribes", "guardrail", "decrease")


def test_decide_guardrail_blocks_ship():
    decision = decide(HEALTHY, WIN, {"spend": (SPEND, LOSS)})

    assert decision.verdict == "Don't ship: guardrail spend got worse."


def test_decide_respects_guardrail_direction():
    rose = decide(HEALTHY, WIN, {"unsubscribes": (UNSUBSCRIBES, WIN)})
    fell = decide(HEALTHY, WIN, {"unsubscribes": (UNSUBSCRIBES, LOSS)})

    assert rose.verdict == "Don't ship: guardrail unsubscribes got worse."
    assert fell.verdict.startswith("Ship")


def test_decide_names_every_broken_guardrail():
    decision = decide(HEALTHY, WIN, {"spend": (SPEND, LOSS), "unsubscribes": (UNSUBSCRIBES, WIN)})

    assert decision.verdict == "Don't ship: guardrail spend, unsubscribes got worse."


def test_decide_srm_first():
    decision = decide(BROKEN, WIN, {"spend": (SPEND, LOSS)})

    assert decision.verdict == recommend(BROKEN, WIN)


@pytest.mark.parametrize("primary", [WIN, FLAT, LOSS])
def test_decide_falls_through_to_primary(primary):
    decision = decide(HEALTHY, primary, {"spend": (SPEND, FLAT)})

    assert decision.verdict == recommend(HEALTHY, primary)


def test_decide_gives_one_reason_per_metric():
    decision = decide(HEALTHY, WIN, {"spend": (SPEND, LOSS), "visit": (SPEND, FLAT)})

    assert len(decision.reasons) == 3
    assert "better" in decision.reasons[0]
    assert "spend" in decision.reasons[1] and "worse" in decision.reasons[1]
    assert "no clear change" in decision.reasons[2]


def test_hillstrom_metric_roles():
    roles = {spec.name: spec.role for spec in HILLSTROM_METRICS}

    assert roles == {"conversion": "primary", "spend": "guardrail", "visit": "guardrail"}


def test_weak_evidence_does_not_break_a_guardrail():
    weak = Effect(-1.0, -1.0, -0.1, 0.10)

    decision = decide(HEALTHY, WIN, {"spend": (SPEND, weak)})

    assert decision.verdict.startswith("Ship")
    assert "no clear change" in decision.reasons[1]

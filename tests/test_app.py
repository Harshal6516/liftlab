from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parent.parent / "app" / "streamlit_app.py")


@pytest.fixture
def app():
    app = AppTest.from_file(APP, default_timeout=120).run()
    assert not app.exception
    return app


def text(app) -> str:
    kinds = (app.markdown, app.caption, app.success, app.warning, app.error, app.info)
    return "\n".join(str(element.value) for kind in kinds for element in kind)


def profit_table(app) -> pd.DataFrame:
    return next(d.value for d in app.dataframe if "Customers contacted" in d.value)


def upload(app, df: pd.DataFrame | bytes):
    content = df if isinstance(df, bytes) else df.to_csv(index=False).encode()
    app.file_uploader(key="upload").upload("test.csv", content, "text/csv").run()
    assert not app.exception
    return app


def experiment(n: int = 400) -> pd.DataFrame:
    rng = np.random.default_rng(42)
    group = np.tile(["control", "new"], n // 2)
    return pd.DataFrame(
        {
            "group": group,
            "bought": (rng.random(n) < np.where(group == "new", 0.6, 0.2)).astype(int),
            "amount": rng.exponential(10, n),
            "city": np.tile(["Pune", "Pune", "Delhi", "Delhi"], n // 4),
        }
    )


def test_app_loads_default(app):
    assert "SRM" in text(app)
    assert "Simulation" in text(app)
    assert "5,000" in text(app)


def test_upload_is_analysed(app):
    upload(app, experiment())

    assert app.selectbox(key="arm").value == "group"
    assert app.selectbox(key="control").value == "control"
    assert app.selectbox(key="primary").value == "bought"
    assert "Ship" in text(app)


def test_bad_upload_shows_error(app):
    upload(app, experiment().assign(group="control"))

    assert "at least two arms" in app.error[0].value


@pytest.mark.parametrize("content", [b"", b"group,bought\n", b"\x89PNG\r\n\x1a\n\x00\xff\xfe"])
def test_unreadable_upload_shows_error(app, content):
    upload(app, content)

    assert len(app.error) == 1


def test_upload_without_numeric_outcome_shows_error(app):
    upload(app, experiment()[["group", "city"]])

    assert "numeric" in app.error[0].value


def test_missing_values_are_dropped_and_counted(app):
    df = experiment().astype({"bought": float})
    df.loc[:9, "bought"] = np.nan
    upload(app, df)

    assert "10 rows" in text(app)
    assert not app.error


def test_same_control_and_treatment_shows_error(app):
    app.selectbox(key="treatment").select(app.selectbox(key="control").value).run()

    assert not app.exception
    assert "different" in app.error[0].value


def test_planned_split_drives_srm(app):
    upload(app, experiment())
    app.number_input(key="planned_share").set_value(80).run()

    assert "Stop: randomisation is broken" in text(app)


def test_plan_a_test(app):
    app.number_input(key="plan_baseline").set_value(10.0)
    app.number_input(key="plan_mde").set_value(1.0)
    app.number_input(key="plan_traffic").set_value(5000).run()

    metrics = {metric.label: metric.value for metric in app.metric}
    assert metrics["Customers per arm"] == "14,751"
    assert metrics["Days needed"] == "6"


def test_invalid_budget_shows_error(app):
    app.number_input(key="budget").set_value(1)
    app.number_input(key="cost").set_value(10.0).run()

    assert not app.exception
    assert "budget" in app.error[0].value


def test_budget_changes_campaign(app):
    before = profit_table(app)
    app.number_input(key="budget").set_value(100_000).run()
    after = profit_table(app)

    assert not app.exception
    assert not before.equals(after)
    assert after["Customers contacted"].iloc[0] == 10_000


def test_every_campaign_loads(app):
    campaigns = app.selectbox(key="campaign").options
    assert any("Criteo" in name for name in campaigns)
    assert any("Hillstrom" in name for name in campaigns)
    for name in campaigns:
        app.selectbox(key="campaign").select(name).run()
        assert not app.exception
        assert not app.error


def select(app, **choices):
    for key, value in choices.items():
        app.selectbox(key=key).select(value)
    app.run()
    assert not app.exception
    return app


def verdict(app) -> str:
    boxes = [*app.success, *app.warning, *app.error]
    starts = ("**Ship", "**Keep running", "**Don't ship", "**Stop")
    return next(box.value for box in boxes if box.value.startswith(starts))


def test_mostly_empty_segment_does_not_change_the_decision(app):
    df = experiment(1000)
    df["note"] = np.where(np.arange(1000) < 960, None, np.where(df["city"] == "Pune", "x", "y"))
    upload(app, df)
    before = verdict(app)
    select(app, segment="note")

    assert verdict(app) == before
    assert "500 customers in treatment" in text(app)
    assert "960 customers" in text(app)


def test_blank_covariate_does_not_change_the_decision(app):
    df = experiment(1000)
    df["last_year"] = np.where(df["bought"] == 1, 5.0 + np.arange(1000) % 7, np.nan)
    upload(app, df)
    before = verdict(app)
    select(app, before="last_year")

    assert verdict(app) == before
    assert "missing values" in "\n".join(box.value for box in app.info)


def test_guardrail_blank_for_non_buyers_warns_without_a_false_stop(app):
    df = experiment(1000)
    df["amount"] = df["amount"].where(df["bought"] == 1)
    upload(app, df)
    app.multiselect(key="guardrails").select("amount").run()

    assert not app.exception
    assert not verdict(app).startswith("**Stop")
    assert "500 customers in treatment" in text(app)
    assert "If a blank means zero" in text(app)
    assert "more often in one arm" in text(app)


def test_missing_outcomes_do_not_hide_a_broken_split(app):
    df = pd.DataFrame(
        {
            "group": ["control"] * 500 + ["new"] * 700,
            "bought": [0.0, 1.0] * 500 + [np.nan] * 200,
        }
    )
    upload(app, df)

    assert verdict(app).startswith("**Stop")


def test_rows_without_a_test_group_are_counted(app):
    df = experiment()
    df.loc[:49, "group"] = None
    upload(app, df)

    assert "50 rows have no test group" in text(app)


def test_true_false_outcomes_and_semicolons_are_understood(app):
    df = experiment()
    df["bought"] = df["bought"] == 1
    upload(app, df.to_csv(index=False, sep=";").encode())

    assert app.selectbox(key="primary").value == "bought"
    assert not app.error


def has_verdict(app) -> bool:
    boxes = [*app.success, *app.warning, *app.error]
    return any(b.value.startswith(("**Ship", "**Keep", "**Don't", "**Stop")) for b in boxes)


def test_unknown_group_and_control_are_asked_for_not_guessed(app):
    # The original Hillstrom layout: the test group is "segment", next to other text columns.
    df = experiment(1000)
    df["segment"] = df.pop("group").map({"control": "No E-Mail", "new": "Mens E-Mail"})
    upload(app, df)

    assert app.selectbox(key="arm").value is None
    assert "which column holds the test group" in text(app)
    assert not has_verdict(app)

    select(app, arm="segment")
    assert app.selectbox(key="control").value is None
    assert "which arm is the control" in text(app)
    assert not has_verdict(app)

    select(app, control="No E-Mail")
    assert app.selectbox(key="treatment").value == "Mens E-Mail"
    assert verdict(app).startswith("**Ship")


def test_group_names_are_recognised_in_any_case(app):
    df = experiment().rename(columns={"group": "Group"})
    df["Group"] = df["Group"].str.upper()
    upload(app, df)

    assert app.selectbox(key="arm").value == "Group"
    assert app.selectbox(key="control").value == "CONTROL"
    assert has_verdict(app)


def test_zero_one_group_column_uses_zero_as_control(app):
    df = experiment()
    df["treatment"] = (df.pop("group") == "new").astype(int)
    upload(app, df)

    assert app.selectbox(key="arm").value == "treatment"
    assert app.selectbox(key="control").value == 0
    assert has_verdict(app)


@pytest.mark.parametrize("extra", [True, False])
def test_unclear_main_outcome_is_asked_for_not_guessed(app, extra):
    # Several 0/1 columns, or none: the first may describe customers before the test.
    df = experiment(1000)
    if extra:
        df.insert(0, "newbie", np.tile([0, 0, 1, 1], 250))
    else:
        df = df.drop(columns="bought").assign(customer_id=range(1000))
    upload(app, df)

    assert app.selectbox(key="primary").value is None
    assert "main outcome" in text(app)
    assert not has_verdict(app)

    select(app, primary="bought" if extra else "amount")
    assert has_verdict(app)

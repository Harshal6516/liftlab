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

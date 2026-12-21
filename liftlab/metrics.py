"""Hillstrom metric layer: metrics are defined once, in sql/, and run on DuckDB."""

from pathlib import Path

import duckdb
import pandas as pd

SQL_DIR = Path(__file__).parent.parent / "sql"

ARM_NAMES = {"Mens E-Mail": "mens", "Womens E-Mail": "womens", "No E-Mail": "control"}
SEGMENT_COLUMNS = ("history_segment", "zip_code", "channel", "newbie", "mens", "womens")


def connect(csv_path: Path) -> duckdb.DuckDBPyConnection:
    """Open an in-memory database with a `hillstrom` view that has a clean `arm` column."""
    con = duckdb.connect()
    con.from_csv_auto(str(csv_path)).create_view("raw_hillstrom")

    found = {row[0] for row in con.sql("SELECT DISTINCT segment FROM raw_hillstrom").fetchall()}
    unknown = found - ARM_NAMES.keys()
    if unknown:
        con.close()
        raise ValueError(f"Unknown experiment arms in {csv_path}: {sorted(map(str, unknown))}")

    cases = " ".join(f"WHEN '{raw}' THEN '{arm}'" for raw, arm in ARM_NAMES.items())
    con.execute(
        f"CREATE VIEW hillstrom AS SELECT *, CASE segment {cases} END AS arm FROM raw_hillstrom"
    )
    return con


def arm_metrics(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Visit rate, conversion rate and mean spend for each arm."""
    return con.sql((SQL_DIR / "arm_metrics.sql").read_text(encoding="utf-8")).df()


def segment_metrics(con: duckdb.DuckDBPyConnection, segment_col: str) -> pd.DataFrame:
    """The same metrics for each value of one pre-experiment customer attribute and arm."""
    if segment_col not in SEGMENT_COLUMNS:
        raise ValueError(f"segment_col must be one of {SEGMENT_COLUMNS}, got {segment_col!r}")
    query = (SQL_DIR / "segment_metrics.sql").read_text(encoding="utf-8")
    return con.sql(query.replace("{segment_col}", segment_col)).df()

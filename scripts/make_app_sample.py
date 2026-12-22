"""Make the app's default dataset: 5,000 Hillstrom customers, keeping arm and outcome rates.

Usage: python scripts/make_app_sample.py   (needs: python -m data.download hillstrom)
"""

from pathlib import Path

from liftlab.metrics import connect
from liftlab.uplift import stratified_split

ROOT = Path(__file__).parent.parent
SAMPLE_SIZE = 5000

if __name__ == "__main__":
    with connect(ROOT / "data" / "raw" / "hillstrom.csv") as con:
        df = con.sql("SELECT * FROM hillstrom").df()
    strata = df["arm"] + df["visit"].astype(str) + df["conversion"].astype(str)
    _, sample = stratified_split(strata.to_numpy(), test_share=SAMPLE_SIZE / len(df))
    # "segment" repeats "arm" under its original name.
    df = df.drop(columns="segment")
    df.iloc[sample].to_csv(ROOT / "artifacts" / "hillstrom_sample.csv", index=False)
    print(f"{len(sample):,} customers saved")

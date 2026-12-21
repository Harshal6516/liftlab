"""Download the raw datasets. Usage: python -m data.download hillstrom|criteo"""

import argparse
import shutil
import urllib.request
from pathlib import Path

RAW_DIR = Path(__file__).parent / "raw"

SOURCES = {
    "hillstrom": (
        "http://www.minethatdata.com/"
        "Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv",
        "hillstrom.csv",
    ),
    "criteo": (
        "https://huggingface.co/datasets/criteo/criteo-uplift/resolve/main/"
        "criteo-research-uplift-v2.1.csv.gz",
        "criteo.csv.gz",
    ),
}


def download(name: str, raw_dir: Path = RAW_DIR) -> Path:
    """Fetch one dataset into raw_dir, skipping it if the file already exists."""
    if name not in SOURCES:
        raise ValueError(f"Unknown dataset {name!r}; choose from {sorted(SOURCES)}")
    url, filename = SOURCES[name]
    target = raw_dir / filename
    if target.exists():
        return target

    raw_dir.mkdir(parents=True, exist_ok=True)
    # Write to a temporary name so an interrupted download never looks complete.
    partial = target.with_name(target.name + ".part")
    try:
        with urllib.request.urlopen(url, timeout=60) as response, partial.open("wb") as out:
            shutil.copyfileobj(response, out)
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", choices=sorted(SOURCES))
    print(download(parser.parse_args().dataset))

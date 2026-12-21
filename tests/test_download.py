import pytest

from data import download


def test_download_writes_file(tmp_path, monkeypatch):
    source = tmp_path / "source.csv"
    source.write_text("a,b\n1,2\n")
    monkeypatch.setitem(download.SOURCES, "hillstrom", (source.as_uri(), "hillstrom.csv"))

    path = download.download("hillstrom", raw_dir=tmp_path / "raw")

    assert path == tmp_path / "raw" / "hillstrom.csv"
    assert path.read_text() == "a,b\n1,2\n"


def test_download_skips_existing_file(tmp_path, monkeypatch):
    monkeypatch.setitem(download.SOURCES, "hillstrom", ("file:///missing.csv", "hillstrom.csv"))
    (tmp_path / "hillstrom.csv").write_text("already here")

    path = download.download("hillstrom", raw_dir=tmp_path)

    assert path.read_text() == "already here"


def test_failed_download_leaves_no_file(tmp_path, monkeypatch):
    missing = (tmp_path / "missing.csv").as_uri()
    monkeypatch.setitem(download.SOURCES, "hillstrom", (missing, "hillstrom.csv"))

    with pytest.raises(OSError):
        download.download("hillstrom", raw_dir=tmp_path / "raw")

    assert list((tmp_path / "raw").iterdir()) == []


def test_unknown_dataset_raises():
    with pytest.raises(ValueError, match="Unknown dataset"):
        download.download("titanic")

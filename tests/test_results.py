from liftlab.results import write_section


def test_write_section_replaces_not_duplicates(tmp_path):
    path = tmp_path / "RESULTS.md"
    path.write_text("# Results\n", encoding="utf-8")

    write_section("a", "first body", "python first.py", path)
    write_section("b", "other body", "python other.py", path)
    write_section("a", "second body ₹5 \\1", "python second.py", path)

    text = path.read_text(encoding="utf-8")
    assert text.startswith("# Results\n")
    assert text.count("<!-- a:start -->") == 1
    assert text.count("<!-- a:end -->") == 1
    assert "first body" not in text
    assert "second body ₹5 \\1" in text
    assert "Command: `python second.py`" in text
    assert "other body" in text


def test_write_section_creates_missing_file(tmp_path):
    path = tmp_path / "RESULTS.md"

    write_section("a", "body", "python run.py", path)

    assert "body" in path.read_text(encoding="utf-8")

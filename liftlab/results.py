"""Write measured numbers into RESULTS.md, one replaceable section per result."""

from pathlib import Path


def write_section(name: str, body_md: str, command: str, path: Path = Path("RESULTS.md")) -> None:
    """Replace the named section, or append it if it is not in the file yet."""
    start, end = f"<!-- {name}:start -->", f"<!-- {name}:end -->"
    block = f"{start}\n## {name}\n\n{body_md.strip()}\n\nCommand: `{command}`\n{end}"

    text = path.read_text(encoding="utf-8") if path.exists() else ""
    if start in text and end in text:
        before, rest = text.split(start, 1)
        after = rest.split(end, 1)[1]
        text = before + block + after
    else:
        text = (text.rstrip() + "\n\n" if text.strip() else "") + block + "\n"
    path.write_text(text, encoding="utf-8", newline="\n")

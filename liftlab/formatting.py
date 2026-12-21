"""Small helpers for showing numbers in RESULTS.md."""


def markdown_table(header: list[str], rows: list[list[str]]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(line) + " |" for line in lines)


def points(value: float) -> str:
    return f"{100 * value:+.2f} pp"


def dollars(value: float) -> str:
    return f"{'-' if value < 0 else '+'}${abs(value):.2f}"

from rows import parse_row


def test_plain():
    assert parse_row("x,y,z") == ["x", "y", "z"]


def test_escaped_quote():
    assert parse_row('"he said ""hi""",2') == ['he said "hi"', "2"]


def test_empty_fields():
    assert parse_row("a,,c") == ["a", "", "c"]

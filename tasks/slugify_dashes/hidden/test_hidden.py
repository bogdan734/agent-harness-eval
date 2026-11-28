from slug import slugify


def test_simple():
    assert slugify("Hello World") == "hello-world"


def test_numbers_kept():
    assert slugify("Top 10 Tips") == "top-10-tips"


def test_only_symbols():
    assert slugify("!!!") == ""


def test_already_slug():
    assert slugify("a-b-c") == "a-b-c"

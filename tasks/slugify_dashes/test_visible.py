from slug import slugify


def test_collapses_and_trims():
    assert slugify("  Hello,  World!  ") == "hello-world"

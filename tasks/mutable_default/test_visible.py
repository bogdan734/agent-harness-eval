from tags import add_tag


def test_calls_do_not_share_state():
    add_tag("a")
    assert add_tag("b") == ["b"]

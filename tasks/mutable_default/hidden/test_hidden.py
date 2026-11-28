from tags import add_tag


def test_fresh_list_each_time():
    assert add_tag("x") == ["x"]
    assert add_tag("y") == ["y"]


def test_appends_to_given_list():
    given = ["a"]
    assert add_tag("b", given) == ["a", "b"]
    assert given == ["a", "b"]

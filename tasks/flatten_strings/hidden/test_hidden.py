from flat import flatten


def test_deep_nesting():
    assert flatten([1, [2, [3, [4]]], 5]) == [1, 2, 3, 4, 5]


def test_tuples_flattened():
    assert flatten([(1, 2), [3]]) == [1, 2, 3]


def test_strings_and_numbers():
    assert flatten(["x", 1, ["y", [2]]]) == ["x", 1, "y", 2]

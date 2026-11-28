from flat import flatten


def test_strings_are_atoms():
    assert flatten(["ab", ["cd"]]) == ["ab", "cd"]

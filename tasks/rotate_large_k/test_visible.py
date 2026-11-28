from rotate import rotate


def test_k_larger_than_length():
    assert rotate([1, 2, 3], 4) == [3, 1, 2]

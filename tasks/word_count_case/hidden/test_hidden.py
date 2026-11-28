from words import word_counts


def test_simple():
    assert word_counts("a b a") == {"a": 2, "b": 1}


def test_empty():
    assert word_counts("") == {}


def test_apostrophes_kept():
    assert word_counts("Don't stop, don't!") == {"don't": 2, "stop": 1}

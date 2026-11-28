from dedupe import dedupe


def test_keeps_first_occurrence_order():
    assert dedupe(["b", "a", "b", "c"]) == ["b", "a", "c"]

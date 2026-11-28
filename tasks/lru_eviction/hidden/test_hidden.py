from cache import LRU


def test_update_refreshes_recency():
    c = LRU(2)
    c.put("a", 1)
    c.put("b", 2)
    c.put("a", 10)
    c.put("c", 3)
    assert c.get("b") is None
    assert c.get("a") == 10


def test_capacity_respected():
    c = LRU(3)
    for k in "abcde":
        c.put(k, k)
    assert [c.get(k) for k in "abcde"] == [None, None, "c", "d", "e"]


def test_missing_key():
    assert LRU(1).get("zzz") is None

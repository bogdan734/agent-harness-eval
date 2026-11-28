The LRU cache evicts the wrong key. After `put('a')`, `put('b')`, `get('a')`, `put('c')` with capacity 2, 'b' should be evicted, but 'a' is.

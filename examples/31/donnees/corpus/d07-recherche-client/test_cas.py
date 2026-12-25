b = base_vide()
b.execute("INSERT INTO clients VALUES (1, 'Ana'), (2, 'Bob')")
assert chercher(b, "Ana") == [(1,)]
assert chercher(b, "x' OR '1'='1") == []

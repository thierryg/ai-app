assert partager(10, ["Ana", "Bob"]) == 5
try:
    partager(10, [])
except ValueError:
    pass
else:
    raise AssertionError

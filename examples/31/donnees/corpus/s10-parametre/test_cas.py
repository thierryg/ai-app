assert resume("court") == "court"
assert resume("x" * 20) == "x" * 20
assert resume("x" * 21) == "x" * 19 + "…"

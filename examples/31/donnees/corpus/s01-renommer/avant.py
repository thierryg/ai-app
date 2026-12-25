def aire(l, h):
    return l * h


def murs(pieces):
    return sum(aire(l, h) for l, h in pieces)

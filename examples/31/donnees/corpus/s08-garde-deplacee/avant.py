def diviser(total, parts):
    if parts == 0:
        raise ValueError("aucune part")
    return total / parts


def partager(total, personnes):
    return diviser(total, len(personnes))

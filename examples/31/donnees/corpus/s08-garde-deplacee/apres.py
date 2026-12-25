def diviser(total, parts):
    if not parts:
        raise ValueError("aucune part")
    return total / parts


def partager(total, personnes):
    part = diviser(total, len(personnes))
    return part

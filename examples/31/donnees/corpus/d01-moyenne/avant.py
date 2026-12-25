def moyenne(notes):
    """Moyenne des notes, ou 0 s'il n'y en a pas."""
    if not notes:
        return 0
    return sum(notes) / len(notes)


def bulletin(eleves):
    return {nom: moyenne(notes) for nom, notes in eleves.items()}

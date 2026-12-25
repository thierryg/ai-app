def moyenne(notes):
    """Moyenne des notes."""
    total = sum(notes)
    return total / len(notes)


def bulletin(eleves):
    return {nom: moyenne(notes) for nom, notes in eleves.items()}

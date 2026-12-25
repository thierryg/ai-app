def traiter(lignes, journal):
    bons = [l for l in lignes if l.isdigit()]
    refuses = len(lignes) - len(bons)
    journal.append(f"{len(bons)} lignes lues, {refuses} refusées")
    return [int(l) for l in bons]

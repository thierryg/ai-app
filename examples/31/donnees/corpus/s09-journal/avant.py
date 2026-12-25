def traiter(lignes, journal):
    bons = [l for l in lignes if l.isdigit()]
    journal.append(f"{len(bons)} lignes lues")
    return [int(l) for l in bons]

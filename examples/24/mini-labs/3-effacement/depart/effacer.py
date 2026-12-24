"""Effacer une personne partout, et pouvoir le prouver sans garder qui elle était."""


def effacer(db, client, cle):
    """Rend {endroit: nombre d'éléments}, avec les clés clients, documents, fragments, cache et conservés."""
    db.execute("DELETE FROM clients WHERE id = ?", (client,))
    # À FAIRE : où sont les autres copies ? Lesquelles faut-il garder, et pourquoi ?
    return {"clients": 1}


def rejouer(db, cle):
    """À FAIRE : une sauvegarde d'hier vient d'être restaurée. Qui est revenu ? Rend la liste des clients effacés de nouveau."""
    return []

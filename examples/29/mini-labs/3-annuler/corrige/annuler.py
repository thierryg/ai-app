"""Annuler une action déjà faite : du dernier au premier, en vérifiant, et en disant ce qui ne se défait pas."""
INVERSES = {"arreter": "demarrer", "demarrer": "arreter", "regler": "regler"}


def preparer(faits):
    """`faits` : actions réussies, de la plus ancienne à la plus récente : (outil, cible, avant). Rend (gestes, irréversibles)."""
    gestes, restent = [], []
    for outil, cible, avant in reversed(faits):
        if outil not in INVERSES or (outil == "regler" and avant is None):
            restent.append((outil, cible))                         # Sans l'état d'avant, un réglage ne se défait pas non plus.
        else:
            gestes.append((INVERSES[outil], cible, avant))
    return gestes, restent


def annuler(gestes, agir, lire):
    """`agir(outil, cible, valeur)` peut lever une exception. `lire(cible)` rend l'état. Rend (défaits, non défaits)."""
    for i, (outil, cible, valeur) in enumerate(gestes):
        try:
            agir(outil, cible, valeur)
        except Exception:
            return gestes[:i], gestes[i:]
        if outil == "regler" and lire(cible) != valeur:            # L'outil a dit oui. Le monde est-il d'accord ?
            return gestes[:i], gestes[i:]
    return gestes, []

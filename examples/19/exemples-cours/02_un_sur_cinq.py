"""Cinq factures arrivent, la troisième est illisible. Trois façons d'avancer, trois résultats."""
FACTURES = ["84,50", "120,00", "douze euros", "33,10", "9,99"]


def lire(texte):
    return float(texte.replace(",", "."))


def lot(factures):
    """Le nœud reçoit la liste entière. Une erreur arrête tout le nœud."""
    try:
        return [lire(f) for f in factures], []
    except ValueError:
        return [], ["le lot entier"]


def un_par_un(factures):
    """Chaque facture voyage seule, dans son propre message."""
    classees, perdues = [], []
    for f in factures:
        try:
            classees.append(lire(f))
        except ValueError:
            perdues.append(f)
    return classees, perdues


def lot_qui_continue(factures):
    """Le nœud « continue en cas d'erreur » : la facture fautive reste dans la liste, avec un champ de plus."""
    sortie = []
    for f in factures:
        try:
            sortie.append({"texte": f, "montant": lire(f)})
        except ValueError as erreur:
            sortie.append({"texte": f, "error": str(erreur)})
    return sortie


if __name__ == "__main__":
    for nom, faire in (("lot entier", lot), ("un par un", un_par_un)):
        classees, perdues = faire(FACTURES)
        print(f"{nom:<20} : {len(classees)} classées, à reprendre : {perdues}")
    suite = lot_qui_continue(FACTURES)
    print(f"{'lot qui continue':<20} : {len(suite)} passent à l'étape suivante, dont {sum('error' in s for s in suite)} sans montant")

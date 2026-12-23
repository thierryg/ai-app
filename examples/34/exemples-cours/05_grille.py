"""Une grille de choix : les critères éliminatoires d'abord, les notes ensuite."""

POIDS = {"reprise": 5, "prise_en_main": 2, "outils": 3}
# Notes de 0 à 5 données par une équipe fictive, après un essai d'une journée par candidat.
CANDIDATS = {
    "A": {"etat": "actif", "auto_hebergeable": True, "reprise": 5, "prise_en_main": 2, "outils": 5},
    "B": {"etat": "actif", "auto_hebergeable": True, "reprise": 3, "prise_en_main": 5, "outils": 5},
    "C": {"etat": "archivé", "auto_hebergeable": True, "reprise": 5, "prise_en_main": 5, "outils": 5},
    "D": {"etat": "actif", "auto_hebergeable": False, "reprise": 4, "prise_en_main": 5, "outils": 5},
}


def raison_d_elimination(fiche):
    if fiche["etat"] == "archivé":
        return "projet archivé"
    if not fiche["auto_hebergeable"]:
        return "données hors de l'entreprise"
    return None


def note(fiche, poids):
    return sum(poids[c] * fiche[c] for c in poids) / sum(poids.values())


def classer(candidats, poids):
    gardes = {nom: note(f, poids) for nom, f in candidats.items() if not raison_d_elimination(f)}
    return sorted(gardes.items(), key=lambda x: (-x[1], x[0]))


if __name__ == "__main__":
    for nom, fiche in CANDIDATS.items():
        print(f"{nom} : note {note(fiche, POIDS):.1f}  {raison_d_elimination(fiche) or 'retenu'}")
    print("classement :", ", ".join(f"{nom} {n:.1f}" for nom, n in classer(CANDIDATS, POIDS)))

"""« Effacez mes données. » Où sont-elles ? On suit chaque copie."""
FLUX = {                                                        # endroit : ceux qui en reçoivent une copie
    "formulaire": ["base clients"],
    "base clients": ["index de recherche", "sauvegarde", "journal", "fournisseur du modèle"],
    "index de recherche": ["cache des réponses"],
    "journal": ["traces", "jeu d'évaluation"],
    "jeu d'évaluation": ["modèle ajusté"],
}
MOYEN = {"base clients": "supprimer la ligne", "index de recherche": "supprimer les fragments et leurs vecteurs", "cache des réponses": "vider les entrées",
         "sauvegarde": "laisser expirer, 30 jours, et rejouer l'effacement après toute restauration", "journal": "durée courte ; numéro au lieu du nom",
         "traces": "durée courte ; aucun contenu", "jeu d'évaluation": "retirer l'exemple", "fournisseur du modèle": "le lui demander, garder sa réponse",
         "modèle ajusté": "difficile : filtrer, puis réentraîner sans l'exemple"}


def copies(depart):
    vus, a_voir = [], [depart]
    while a_voir:
        lieu = a_voir.pop(0)
        if lieu not in vus:
            vus.append(lieu)
            a_voir += FLUX.get(lieu, [])
    return vus[1:]


if __name__ == "__main__":
    for lieu in copies("formulaire"):
        print(f"{lieu:22} {MOYEN[lieu]}")

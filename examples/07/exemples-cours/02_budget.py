"""Répartir une fenêtre de contexte : d'abord ce qui est obligatoire, puis le reste par priorité."""


def repartir(fenetre, reserve, demandes):
    """« demandes » : (nom, minimum, maximum), de la plus importante à la moins importante."""
    reste = fenetre - reserve - sum(minimum for _, minimum, _ in demandes)
    if reste < 0:
        raise ValueError(f"il manque {-reste} jetons, même au minimum")
    parts = {}
    for nom, minimum, maximum in demandes:
        ajout = min(reste, maximum - minimum)
        parts[nom] = minimum + ajout
        reste -= ajout
    return parts, reste


DEMANDES = [("consigne et outils", 900, 900), ("question", 50, 500), ("documents", 1500, 4000),
            ("historique", 300, 6000), ("exemples", 0, 1200)]
for fenetre in (8192, 16384, 4096):
    print(f"\nfenêtre de {fenetre} jetons, dont 1500 réservés à la réponse")
    try:
        parts, libre = repartir(fenetre, 1500, DEMANDES)
        for nom, part in parts.items():
            print(f"  {nom:20}{part:6}")
        print(f"  {'marge':20}{libre:6}")
    except ValueError as erreur:
        print("  impossible :", erreur)

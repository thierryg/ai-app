"""Six spans arrivent en désordre. Le numéro du parent suffit pour reconstruire l'histoire, et voir où passe le temps."""
SPANS = [  # numéro, parent, nom, début et fin en secondes
    ("d4", "a1", "execute_tool lire_journal", 1.4, 1.5), ("a1", None, "invoke_agent exploitation", 0.0, 9.0),
    ("f6", "a1", "chat", 8.0, 8.9), ("c3", "a1", "chat", 0.1, 1.3), ("e5", "a1", "execute_tool redemarrer", 1.6, 7.9),
    ("b7", "e5", "POST /services/cache/redemarrer", 1.7, 7.8),
]


def afficher(parent=None, niveau=0):
    for numero, _, nom, debut, fin in sorted((s for s in SPANS if s[1] == parent), key=lambda s: s[3]):
        enfants = sum(f - d for _, p, _, d, f in SPANS if p == numero)
        barre = " " * round(debut * 3) + "█" * max(1, round((fin - debut) * 3))
        print(f"{'  ' * niveau + nom:<36}{fin - debut:4.1f} s   propre {fin - debut - enfants:4.1f} s  |{barre}")
        afficher(numero, niveau + 1)


afficher()

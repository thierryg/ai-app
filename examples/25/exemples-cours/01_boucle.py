"""Commander, ou décrire ? Les mêmes pannes, une liste d'ordres et une boucle."""
import random

PANNES = {3: "une copie meurt", 6: "deux copies meurent", 9: "quelqu'un en ajoute trois à la main"}


def panne(tour, copies, hasard):
    if tour in (3, 6):
        for _ in range(tour // 3):
            copies.pop(hasard.randrange(len(copies)))
    elif tour == 9:
        copies += ["à la main"] * 3


def vivre(reconcilier, voulues=3, tours=12):
    """Rend le nombre de copies à chaque tour, après le travail éventuel de la boucle."""
    hasard, copies, histoire = random.Random(25), [f"copie-{i}" for i in range(voulues)], []        # L'ordre initial : « créer trois copies ».
    numero = voulues
    for tour in range(tours):
        panne(tour, copies, hasard)
        if reconcilier:                                          # Trois lignes : c'est tout Kubernetes, en petit.
            while len(copies) < voulues:
                copies.append(f"copie-{numero}")
                numero += 1
            del copies[voulues:]
        histoire.append(len(copies))
    return histoire


if __name__ == "__main__":
    print("tour              ", " ".join(f"{t:2}" for t in range(12)))
    print("j'ai commandé 3   ", " ".join(f"{n:2}" for n in vivre(False)))
    print("je veux 3         ", " ".join(f"{n:2}" for n in vivre(True)))
    for tour, texte in PANNES.items():
        print(f"  tour {tour} : {texte}")

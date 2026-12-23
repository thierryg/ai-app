"""Essayer d'abord le petit modèle : quand est-ce rentable ? Coût moyen = petit + vérification + (1 - réussite) x grand."""


def cascade(petit, verification, grand, reussite):
    return petit + verification + (1 - reussite) * grand


if __name__ == "__main__":
    print("réussite du petit   grand = 40 x petit   grand = 3 x petit      (coût, base 1 = tout au grand)")
    for reussite in (0.9, 0.6, 0.3):
        lignes = [cascade(1, 1, grand, reussite) / grand for grand in (40, 3)]
        print(f"{reussite:17.0%}   {lignes[0]:18.2f}   {lignes[1]:17.2f}")

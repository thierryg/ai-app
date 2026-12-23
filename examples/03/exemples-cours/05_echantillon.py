"""Combien de requêtes la version candidate doit-elle recevoir avant de conclure ?"""
import math


def chance_de_voir(taux, requetes):
    """Probabilité de voir au moins un échec."""
    return 1 - (1 - taux) ** requetes


def requetes_necessaires(taux, confiance=0.95):
    return math.ceil(math.log(1 - confiance) / math.log(1 - taux))


def fausse_alerte(taux_normal, requetes, seuil):
    """Probabilité qu'une version SAINE dépasse le seuil par simple malchance."""
    admis = math.floor(requetes * seuil)
    sous_le_seuil = sum(math.comb(requetes, k) * taux_normal**k * (1 - taux_normal) ** (requetes - k)
                        for k in range(admis + 1))
    return 1 - sous_le_seuil


if __name__ == "__main__":
    print("défaut touchant   requêtes nécessaires   vu avec 20 requêtes")
    for taux in (0.5, 0.1, 0.05, 0.01):
        print(f"{taux:>14.0%}{requetes_necessaires(taux):>23}{chance_de_voir(taux, 20):>22.0%}")
    print("\nversion saine (0,2 % d'échecs), seuil de 1 % : refusée à tort")
    for n in (20, 200, 2000):
        print(f"{n:>6} requêtes : {fausse_alerte(0.002, n, 0.01):.1%}")

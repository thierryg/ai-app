"""Combien de cas faut-il pour voir un progrès ? Et que valent des cas qui se ressemblent ?"""
import math


def cas_utiles(ecart, changements):
    """changements : part des cas dont le résultat change d'une version à l'autre. Voir l'écart huit fois sur dix."""
    return math.ceil((1.96 + 0.84) ** 2 * (changements - ecart ** 2) / ecart ** 2)


print("un cas sur cinq change de résultat d'une version à l'autre")
for ecart in (0.10, 0.05, 0.02, 0.01):
    print(f"  voir un écart de {ecart:>4.0%} : {cas_utiles(ecart, 0.20):>6} cas")


def erreur_type(ecarts, groupes):
    moyenne, sommes = sum(ecarts) / len(ecarts), {}
    for e, g in zip(ecarts, groupes):
        sommes[g] = sommes.get(g, 0) + e - moyenne
    return math.sqrt(sum(s * s for s in sommes.values())) / len(ecarts)


ecarts = [1] * 10 + [0] * 90                            # Dix cas gagnés, qui viennent tous du même document.
for nom, groupes in (("cent cas indépendants", range(100)), ("dix documents, dix questions chacun", [i // 10 for i in range(100)])):
    e = erreur_type(ecarts, groupes)
    print(f"{nom:<36} +10 %, de {0.1 - 1.96 * e:+.0%} à {0.1 + 1.96 * e:+.0%}")

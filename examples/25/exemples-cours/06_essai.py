"""Une version à l'essai sur 5 % du trafic. Combien de temps faut-il attendre avant d'y croire ?"""
import math
import random


def au_plus(k, n, p):
    """Probabilité d'avoir au plus k échecs sur n demandes, si le vrai taux est p."""
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k + 1))


def verdict(echecs, demandes, permis=0.01, certitude=0.95):
    """« retirer » si un bon logiciel ferait rarement si mal. « continuer » si un mauvais ferait rarement si bien."""
    if 1 - au_plus(echecs - 1, demandes, permis) < 1 - certitude:
        return "retirer"
    if au_plus(echecs, demandes, 3 * permis) < 1 - certitude:    # Mauvais : trois fois le taux permis.
        return "continuer"
    return "attendre"


def essai(vrai_taux, graine, pas=50, maximum=3000):
    hasard, echecs = random.Random(graine), 0
    for n in range(pas, maximum + 1, pas):
        echecs += sum(hasard.random() < vrai_taux for _ in range(pas))
        if (v := verdict(echecs, n)) != "attendre":
            return v, n
    return "attendre", maximum


if __name__ == "__main__":
    print("0 échec sur 20  :", verdict(0, 20), "  ← « ça a l'air bon » n'est pas une preuve")
    print("0 échec sur 100 :", verdict(0, 100))
    print("9 échecs sur 300 :", verdict(9, 300), "\n")
    for nom, taux in (("saine, 0,5 % d'échecs", 0.005), ("mauvaise, 5 %", 0.05), ("cassée, 60 %", 0.60)):
        r = [essai(taux, g) for g in range(400)]
        bons = sum(v == ("continuer" if taux < 0.01 else "retirer") for v, _ in r)
        moyenne = sum(n for _, n in r) / len(r)
        print(f"version {nom:22} bon verdict {100 * bons / len(r):5.1f} %, après {moyenne:4.0f} demandes en moyenne")

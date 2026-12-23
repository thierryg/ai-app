"""Un mot est défini par ses voisins : des vecteurs obtenus en comptant, sans réseau de neurones."""
import math
from collections import Counter, defaultdict

CORPUS = """le chat dort sur le tapis . le chien dort sur le tapis . le chat mange la viande . le chien mange la viande .
le serveur lance le service . le serveur arrête le service . le processus lance le service . le processus arrête le service .
un chat boit . un chien boit . un serveur redémarre . un processus redémarre .""".split()


OUTILS = {"le", "la", "un", "sur", "."}      # Trop fréquents pour renseigner sur le sens.


def vecteurs(mots, fenetre=3):
    table = defaultdict(Counter)
    for phrase in " ".join(mots).split(" . "):
        utiles = [m for m in phrase.split() if m not in OUTILS]
        for i, mot in enumerate(utiles):
            for voisin in utiles[max(0, i - fenetre):i] + utiles[i + 1:i + 1 + fenetre]:
                table[mot][voisin] += 1
    return table


def cosinus(a, b):
    produit = sum(a[m] * b[m] for m in a)
    return produit / math.sqrt(sum(x * x for x in a.values()) * sum(x * x for x in b.values()))


if __name__ == "__main__":
    v = vecteurs(CORPUS)
    print("voisins de « chat »  :", dict(v["chat"].most_common(4)))
    for a, b in (("chat", "chien"), ("serveur", "processus"), ("chat", "serveur")):
        print(f"{a:>8} et {b:<10} similarité {cosinus(v[a], v[b]):.2f}")

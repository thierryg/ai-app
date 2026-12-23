"""Mini-lab 2 : un cache exact de réponses. Même équipe, même requête, encore fraîche : on ne repaie pas."""
import hashlib
import json
import random


def cle(equipe, corps):
    """Tout ce qui change la réponse doit entrer dans la clé."""
    return hashlib.sha256(json.dumps(corps["question"]).encode()).hexdigest()      # À corriger.


def cachable(corps, reponse):
    """Quelles réponses ne faut-il jamais garder ?"""
    return True                                 # À compléter.


class Cache:
    def __init__(self, duree):
        self.duree, self.entrees = duree, {}

    def lire(self, cle, instant):
        reponse, depose = self.entrees.get(cle, (None, 0))
        return reponse                          # À compléter : une réponse peut être périmée.

    def ecrire(self, cle, reponse, instant):
        self.entrees[cle] = reponse, instant


def rejouer(trafic, duree):
    """Part des requêtes servies par le cache."""
    cache, servies = Cache(duree), 0
    for instant, equipe, question in trafic:
        k = cle(equipe, {"question": question})
        if cache.lire(k, instant) is None:
            cache.ecrire(k, "réponse", instant)
        else:
            servies += 1
    return servies / len(trafic)


def trafic(repetees, nombre=2000, graine=1):
    """Trafic FABRIQUÉ : une part de questions fréquentes, le reste unique. Une requête toutes les 10 secondes."""
    hasard = random.Random(graine)
    return [(i * 10, "support", f"fréquente {min(int(hasard.expovariate(0.15)), 60)}" if hasard.random() < repetees else f"unique {i}")
            for i in range(nombre)]


if __name__ == "__main__":
    print("durée du cache      60 % de questions fréquentes   10 %")
    for nom, duree in (("5 minutes", 300), ("1 heure", 3600), ("1 jour", 86400)):
        print(f"{nom:12} {rejouer(trafic(0.6), duree):30.0%} {rejouer(trafic(0.1), duree):6.0%}")

"""Garder une trace sur vingt, sans perdre celles qui comptent. Dix mille missions simulées, 1 % en erreur."""
import random

random.seed(22)
missions = [{"trace": f"{random.getrandbits(128):032x}", "erreur": random.random() < 0.01, "duree": random.expovariate(1 / 6)} for _ in range(10_000)]
TAUX = 0.05


def tirage(trace):
    """La décision dépend du seul numéro : tous les services qui voient cette trace décident pareil, sans se parler."""
    return int(trace[-8:], 16) < TAUX * 2**32


def au_debut(m):
    return tirage(m["trace"])


def a_la_fin(m):
    return m["erreur"] or m["duree"] > 30 or tirage(m["trace"])


erreurs = sum(m["erreur"] for m in missions)
for nom, garder in (("au début", au_debut), ("à la fin", a_la_fin)):
    gardees = [m for m in missions if garder(m)]
    print(f"décision {nom} : {len(gardees):>4} traces gardées, {sum(m['erreur'] for m in gardees):>3} erreurs sur {erreurs}")
gardees = [m for m in missions if a_la_fin(m)]
print(f"Attention : {sum(m['erreur'] for m in gardees) / len(gardees):.0%} d'erreurs parmi les traces gardées, {erreurs / len(missions):.0%} en vérité.")
print(f"Deux services qui tirent au sort chacun de leur côté : {TAUX * TAUX:.2%} de traces complètes.")

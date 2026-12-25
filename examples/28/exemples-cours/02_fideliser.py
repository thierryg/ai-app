"""Qui voit la nouvelle version ? Au hasard de chaque question, ou toujours les mêmes personnes ?"""
import random


def fnv(texte):
    h = 2166136261
    for o in texte.encode():
        h = (h ^ o) * 16777619 & 0xFFFFFFFF
    return h


personnes, alea = [f"personne-{i}" for i in range(1000)], random.Random(1)
hasard = sum(0 < sum(alea.random() < 0.10 for _ in range(8)) < 8 for p in personnes)
print(f"8 questions chacune, 10 % au hasard : {hasard} personnes sur 1000 voient les DEUX versions")
dix = {p for p in personnes if fnv(p) % 100 < 10}
cinquante = {p for p in personnes if fnv(p) % 100 < 50}
print(f"empreinte du nom, 10 %              :   0 personne sur 1000, et {len(dix)} voient la nouvelle")
print(f"on passe à 50 % : {len(cinquante)} personnes, dont {len(dix & cinquante)} des {len(dix)} premières")

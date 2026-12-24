"""Pourquoi la fusion peut faire perdre : on retire les mots vides, puis on pondère les deux listes. Aucun modèle nécessaire.

examples/11/mesures/lancer.sh - python3 11/mesures/fusion.py
"""
import collections

import numpy as np
import qualite
from qualite import DONNEES, Bm25, bilan, classer, lire

VIDES = set("""a ai au aux avec c ce ces d dans de des du elle en est et eu il ils j je l la le les leur m ma mais me mes mon n ne
nous on ou par pas plus pour qu que quel quelle quelles quels qui s sa se ses si son sont sur t ta te tu un une vous y combien
comment pourquoi quand""".split())


def rrf_pondere(liste_mots, liste_sens, poids_mots, k=60):
    points = collections.Counter()
    for liste, poids in ((liste_mots, poids_mots), (liste_sens, 1)):
        for rang, i in enumerate(liste, 1):
            points[i] += poids / (k + rang)
    return [i for i, _ in sorted(points.items(), key=lambda p: (-p[1], p[0]))]


if __name__ == "__main__":
    corpus, questions = lire("corpus.jsonl"), lire("questions.jsonl")
    textes = [f["titre"] + "\n" + f["texte"] for f in corpus]
    vecteurs = lambda nom: np.fromfile(DONNEES / f"{nom}.f32", "<f4").reshape(-1, 1024)
    par_sens = [classer(n) for n in vecteurs("questions") @ vecteurs("corpus").T]
    tous_les_mots = [classer(n) for n in map(Bm25(textes).notes, [q["question"] for q in questions])]
    origine = qualite.mots
    qualite.mots = lambda texte: [m for m in origine(texte) if m not in VIDES]
    sans_vides = [classer(n) for n in map(Bm25(textes).notes, [q["question"] for q in questions])]
    print(f"{'':<30}  mots  |  sens  |  réf.")
    bilan("sens seul", par_sens, questions, corpus)
    bilan("BM25", tous_les_mots, questions, corpus)
    bilan("BM25 sans mots vides", sans_vides, questions, corpus)
    for nom, liste in (("hybride", tous_les_mots), ("hybride, sans mots vides", sans_vides)):
        for poids in (1, 0.5, 0.25):
            bilan(f"{nom}, poids {poids}", [rrf_pondere(m, s, poids) for m, s in zip(liste, par_sens)], questions, corpus)
    print("\nla constante k de la fusion, tous les mots gardés :")
    for k in (1, 10, 60):
        bilan(f"hybride, k = {k}", [rrf_pondere(m, s, 1, k) for m, s in zip(tous_les_mots, par_sens)], questions, corpus)

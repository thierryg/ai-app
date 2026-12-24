"""Qui trouve quoi ? Recherche par mots, par sens, hybride, puis reclassée, sur 60 questions de trois genres.

examples/11/mesures/lancer.sh - python3 11/mesures/qualite.py
"""
import collections
import json
import math
import os
import pathlib
import re
import time
import unicodedata

import numpy as np

DONNEES = pathlib.Path(__file__).parent.parent / "donnees"


def lire(nom):
    return [json.loads(l) for l in (DONNEES / nom).read_text("utf-8").splitlines()]


def mots(texte):
    texte = unicodedata.normalize("NFD", texte.lower().replace("œ", "oe").replace("æ", "ae"))
    return re.findall(r"[a-z0-9]+", "".join(c for c in texte if not unicodedata.combining(c)))


class Bm25:
    def __init__(self, textes, k1=1.2, b=0.75):
        self.sacs = [collections.Counter(mots(t)) for t in textes]
        tailles = [s.total() for s in self.sacs]
        moyenne, n = sum(tailles) / len(tailles), len(tailles)
        presence = collections.Counter(m for s in self.sacs for m in s)
        self.idf = {m: math.log(1 + (n - p + 0.5) / (p + 0.5)) for m, p in presence.items()}
        self.k1, self.normes = k1, [k1 * (1 - b + b * t / moyenne) for t in tailles]

    def notes(self, question):
        utiles = [m for m in set(mots(question)) if m in self.idf]
        return np.array([sum(self.idf[m] * s[m] * (self.k1 + 1) / (s[m] + n) for m in utiles) for s, n in zip(self.sacs, self.normes)])


def classer(notes, n=20):
    ordre = np.argsort(-notes, kind="stable")[:n]
    return [int(i) for i in ordre if notes[i] > 0]


def rrf(*listes, k=60):
    points = collections.Counter()
    for liste in listes:
        for rang, i in enumerate(liste, 1):
            points[i] += 1 / (k + rang)
    return [i for i, _ in sorted(points.items(), key=lambda p: (-p[1], p[0]))]


def bilan(nom, resultats, questions, corpus):
    lignes = collections.defaultdict(list)
    for q, r in zip(questions, resultats):
        rang = next((i for i, d in enumerate(r, 1) if corpus[d]["id"] in q["bons"]), 0)
        lignes[q["genre"]].append(rang)
    cases = [f"{sum(r == 1 for r in lignes[g]):>4}{sum(0 < r <= 5 for r in lignes[g]):>4}" for g in ("mots", "sens", "reference")]
    tous = [r for l in lignes.values() for r in l]
    print(f"{nom:<30}{'  |'.join(cases)}  | MRR {sum(1 / r for r in tous if 0 < r <= 10) / len(tous):.2f}", flush=True)


def principal():
    from sentence_transformers import CrossEncoder, SentenceTransformer
    corpus, questions = lire("corpus.jsonl"), lire("questions.jsonl")
    textes = [f["titre"] + "\n" + f["texte"] for f in corpus]
    vecteurs = lambda nom: np.fromfile(DONNEES / f"{nom}.f32", "<f4").reshape(-1, 1024)
    lexical = Bm25(textes)
    par_mots = [classer(lexical.notes(q["question"])) for q in questions]
    par_sens = [classer(n) for n in vecteurs("questions") @ vecteurs("corpus").T]
    hybride = [rrf(m, s)[:20] for m, s in zip(par_mots, par_sens)]
    print("sur 20 questions de chaque genre : premier rang, puis dans les cinq premiers")
    print(f"{'':<30}  mots  |  sens  |  réf.")
    bilan("par mots, BM25", par_mots, questions, corpus)
    bilan("par sens, BGE-M3", par_sens, questions, corpus)
    e5 = SentenceTransformer(os.environ["MODELES"] + "/multilingual-e5-small", device="cpu")
    for prefixes in (("query: ", "passage: "), ("", "")):
        a = e5.encode([prefixes[0] + q["question"] for q in questions], normalize_embeddings=True)
        b = e5.encode([prefixes[1] + t for t in textes], normalize_embeddings=True)
        bilan("par sens, E5 petit" + ("" if prefixes[0] else ", sans préfixe"), [classer(n) for n in a @ b.T], questions, corpus)
    bilan("hybride, RRF", hybride, questions, corpus)
    juge = CrossEncoder(os.environ["MODELES"] + "/bge-reranker-v2-m3", device="cpu", max_length=512)
    for nombre in (5, 20):
        durees, reclasses = [], []
        for q, liste in zip(questions, hybride):
            debut = time.perf_counter()
            notes = juge.predict([(q["question"], textes[i]) for i in liste[:nombre]])
            durees.append(time.perf_counter() - debut)
            reclasses.append([liste[i] for i in np.argsort(-notes, kind="stable")] + liste[nombre:])
        bilan(f"hybride, {nombre} reclassés", reclasses, questions, corpus)
        print(f"    reranking de {nombre} fragments : {sorted(durees)[len(durees) // 2] * 1000:.0f} ms (médiane)")
    for q, m, s, h, r in zip(questions, par_mots, par_sens, hybride, reclasses):
        rang = lambda l: next((i for i, d in enumerate(l, 1) if corpus[d]["id"] in q["bons"]), "-")
        if any(rang(l) not in (1,) for l in (m, s, h, r)):
            print(f"{q['genre']:<10}{rang(m)!s:>3}{rang(s)!s:>4}{rang(h)!s:>4}{rang(r)!s:>4}  {q['question']}")


if __name__ == "__main__":
    principal()

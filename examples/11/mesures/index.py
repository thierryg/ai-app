"""Rappel contre latence : recherche exacte, HNSW et IVF de FAISS sur 100 000 phrases réelles. Lancer phrases.py d'abord.

examples/11/mesures/lancer.sh - python3 11/mesures/index.py
"""
import time

import faiss
import numpy as np

DOSSIER, D, K = "/modeles/tatoeba/", 384, 10
points = np.fromfile(DOSSIER + "phrases.f32", "<f4").reshape(-1, D)
questions = np.fromfile(DOSSIER + "questions.f32", "<f4").reshape(-1, D)


def essayer(nom, index):
    """Une question à la fois, sur un seul cœur : la latence que voit un utilisateur, pas le débit d'un lot."""
    durees, trouves = [], []
    for q in questions:
        debut = time.perf_counter()
        trouves.append(index.search(q[None], K)[1][0])
        durees.append(time.perf_counter() - debut)
    durees.sort()
    rappel = np.mean([len(set(t) & set(e)) / K for t, e in zip(trouves, EXACTS)]) if EXACTS else 1
    print(f"{nom:<26}{rappel:>8.3f}{durees[len(durees) // 2] * 1000:>10.2f}{durees[int(len(durees) * 0.95)] * 1000:>10.2f}", flush=True)
    return trouves


def construire(index, entrainer=False):
    faiss.omp_set_num_threads(8)
    debut = time.perf_counter()
    if entrainer:
        index.train(points)
    index.add(points)
    print(f"--- construit en {time.perf_counter() - debut:.1f} s, {len(faiss.serialize_index(index)) / 1e6:.0f} Mo", flush=True)
    faiss.omp_set_num_threads(1)
    return index


if __name__ == "__main__":
    print(f"{len(points)} vecteurs de {D} nombres, {len(questions)} questions, {K} voisins\n{'':<26}{'rappel':>8}{'p50 ms':>10}{'p95 ms':>10}")
    EXACTS = []
    EXACTS = essayer("exacte", construire(faiss.IndexFlatIP(D)))
    for m in (8, 16, 32):
        index = faiss.IndexHNSWFlat(D, m, faiss.METRIC_INNER_PRODUCT)
        index.hnsw.efConstruction = 100
        construire(index)
        for ef in (10, 32, 100, 300):
            index.hnsw.efSearch = ef
            essayer(f"HNSW m={m} ef={ef}", index)
    index = construire(faiss.IndexIVFFlat(faiss.IndexFlatIP(D), D, 400, faiss.METRIC_INNER_PRODUCT), entrainer=True)
    for visites in (1, 4, 16, 64):
        index.nprobe = visites
        essayer(f"IVF 400, {visites} visités", index)
    index = construire(faiss.IndexScalarQuantizer(D, faiss.ScalarQuantizer.QT_8bit, faiss.METRIC_INNER_PRODUCT), entrainer=True)
    essayer("exacte, 8 bits", index)

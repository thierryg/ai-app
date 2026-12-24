"""Produit releve.jsonl : ce que l'ancien moteur, le nouveau et une recherche exacte ont vraiment répondu aux 60 questions.

examples/11/mesures/lancer.sh 11/incident python3 11/incident/fabriquer.py
"""
import json
import os
import pathlib
import sys

import faiss

ICI = pathlib.Path(__file__).parent
sys.path.insert(0, str(ICI.parent / "mesures"))
from qualite import Bm25, classer, lire  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402

corpus, questions = lire("corpus.jsonl"), lire("questions.jsonl")
textes = [f["titre"] + "\n" + f["texte"] for f in corpus]
modele = SentenceTransformer(os.environ["MODELES"] + "/multilingual-e5-small", device="cpu")
points = modele.encode(["passage: " + t for t in textes], normalize_embeddings=True)
cherches = modele.encode(["query: " + q["question"] for q in questions], normalize_embeddings=True)
index = faiss.IndexHNSWFlat(points.shape[1], 3, faiss.METRIC_INNER_PRODUCT)    # Trop peu de liens…
index.hnsw.efConstruction, index.hnsw.efSearch = 8, 5                           # … et trop peu d'effort.
faiss.omp_set_num_threads(1)
index.add(points)
lexical = Bm25(textes)
ids = lambda liste: [corpus[i]["id"] for i in liste if i >= 0]
with open(ICI / "releve.jsonl", "w", encoding="utf-8") as sortie:
    for q, v in zip(questions, cherches):
        ligne = {"question": q["question"], "bons": q["bons"], "ancien": ids(classer(lexical.notes(q["question"]), 5)),
                 "nouveau": ids(index.search(v[None], 5)[1][0]), "exact": ids(classer(points @ v, 5))}
        sortie.write(json.dumps(ligne, ensure_ascii=False) + "\n")

"""Fait noter par BGE-reranker les 20 premiers fragments de la recherche hybride, pour les 20 questions posées avec d'autres mots.

examples/11/mesures/lancer.sh 11/mini-labs/3-reranker python3 11/mesures/juger.py
"""
import json
import os
import pathlib

import numpy as np
from qualite import DONNEES, Bm25, classer, lire, rrf
from sentence_transformers import CrossEncoder

SORTIE = pathlib.Path(__file__).parent.parent / "mini-labs/3-reranker/jugements.json"

if __name__ == "__main__":
    corpus, questions = lire("corpus.jsonl"), lire("questions.jsonl")
    textes = [f["titre"] + "\n" + f["texte"] for f in corpus]
    lexical = Bm25(textes)
    vecteurs = lambda nom: np.fromfile(DONNEES / f"{nom}.f32", "<f4").reshape(-1, 1024)
    sens = [classer(n) for n in vecteurs("questions") @ vecteurs("corpus").T]
    juge, sortie = CrossEncoder(os.environ["MODELES"] + "/bge-reranker-v2-m3", device="cpu", max_length=512), []
    for q, s in zip(questions, sens):
        if q["genre"] == "sens":
            liste = rrf(classer(lexical.notes(q["question"])), s)[:20]
            notes = juge.predict([(q["question"], textes[i]) for i in liste])
            sortie.append({"question": q["question"], "bons": q["bons"],
                           "candidats": [{"id": corpus[i]["id"], "titre": corpus[i]["titre"], "note": round(float(n), 9)} for i, n in zip(liste, notes)]})
    SORTIE.write_text(json.dumps(sortie, ensure_ascii=False, indent=1), "utf-8")

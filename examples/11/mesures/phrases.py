"""Encode 100 000 phrases françaises de Tatoeba (CC BY 2.0 FR) avec le petit E5, pour mesurer les index sur de vrais vecteurs.

curl -O https://downloads.tatoeba.org/exports/per_language/fra/fra_sentences.tsv.bz2
docker run --rm -i -v cursus-modeles:/modeles -v "$PWD/examples/11/mesures:/m:ro" cursus-ia/recherche:1 python3 /m/phrases.py < fra_sentences.tsv.bz2
(sur un dossier que Docker ne peut pas monter, copiez ce fichier dans un dossier local)
"""
import bz2
import pathlib
import random
import sys
import time

import numpy as np
from sentence_transformers import SentenceTransformer

SORTIE = pathlib.Path("/modeles/tatoeba")
PHRASES, QUESTIONS = 100_000, 500

if __name__ == "__main__":
    lignes = bz2.decompress(sys.stdin.buffer.read()).decode("utf-8").splitlines()
    textes = sorted({l.split("\t")[2] for l in lignes})
    random.Random(11).shuffle(textes)
    textes = textes[:PHRASES + QUESTIONS]
    print(len(lignes), "phrases reçues,", len(textes), "gardées", flush=True)
    modele = SentenceTransformer("/modeles/multilingual-e5-small", device="cpu")
    debut = time.perf_counter()
    vecteurs = modele.encode(["passage: " + t for t in textes], batch_size=256, normalize_embeddings=True).astype("<f4")
    print(f"{len(textes) / (time.perf_counter() - debut):.0f} phrases par seconde")
    SORTIE.mkdir(exist_ok=True)
    (SORTIE / "phrases.txt").write_text("\n".join(textes[:PHRASES]), "utf-8")
    vecteurs[:PHRASES].tofile(SORTIE / "phrases.f32")
    vecteurs[PHRASES:].tofile(SORTIE / "questions.f32")

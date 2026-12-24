"""Calcule les vecteurs du corpus et des questions avec BGE-M3. Un fichier .f32 : des nombres de 4 octets, petit-boutistes, à la suite."""
import json
import os
import pathlib

import numpy as np
from sentence_transformers import SentenceTransformer

ICI = pathlib.Path(__file__).parent


def lire(nom):
    return [json.loads(l) for l in (ICI / nom).read_text("utf-8").splitlines()]


if __name__ == "__main__":
    modele = SentenceTransformer(os.environ["MODELES"] + "/bge-m3", device="cpu")
    for nom, textes in (("corpus", [f["titre"] + "\n" + f["texte"] for f in lire("corpus.jsonl")]),
                        ("questions", [q["question"] for q in lire("questions.jsonl")])):
        vecteurs = modele.encode(textes, batch_size=8, normalize_embeddings=True).astype("<f4")
        vecteurs.tofile(ICI / f"{nom}.f32")
        print(nom, vecteurs.shape)

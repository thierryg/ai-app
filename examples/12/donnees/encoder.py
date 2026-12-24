"""Écrit les vecteurs BGE-M3 des deux découpages. Se lance dans l'image de recherche, voir mesures/lancer.sh."""
import json
import pathlib

from sentence_transformers import SentenceTransformer

ICI = pathlib.Path(__file__).parent
modele = SentenceTransformer("/modeles/bge-m3", device="cpu")
for nom in ("naif", "structure"):
    fragments = [json.loads(ligne) for ligne in open(ICI / f"{nom}.jsonl", encoding="utf-8")]
    textes = [f"{f['titre']}\n{f['texte']}".strip() for f in fragments]
    modele.encode(textes, batch_size=8, normalize_embeddings=True).astype("<f4").tofile(ICI / f"{nom}.f32")
    print(nom, len(textes))

"""Service de recherche à réglages : deux découpages, avec ou sans les mots, avec ou sans reranking.

108 fragments : une recherche exacte en mémoire suffit, comme vu au chapitre 11.
"""
import collections
import hmac
import http.server
import json
import math
import os
import pathlib
import re
import threading
import unicodedata

import numpy
import torch
from sentence_transformers import CrossEncoder, SentenceTransformer

DONNEES = pathlib.Path(os.environ.get("DONNEES", "/donnees"))
JETONS = json.loads(os.environ["JETONS"])
VERROU = threading.Lock()                       # Un calcul à la fois : deux en même temps se gêneraient.


def mots(texte):
    sans_accent = "".join(c for c in unicodedata.normalize("NFD", texte.casefold()) if not unicodedata.combining(c))
    return re.findall(r"[a-z0-9]+", sans_accent.replace("œ", "oe"))


class Corpus:
    def __init__(self, nom):
        self.fragments = [json.loads(ligne) for ligne in open(DONNEES / f"{nom}.jsonl", encoding="utf-8")]
        self.vecteurs = numpy.fromfile(DONNEES / f"{nom}.f32", "<f4").reshape(len(self.fragments), -1)
        self.index, longueurs = collections.defaultdict(list), []
        for i, f in enumerate(self.fragments):
            compte = collections.Counter(mots(f"{f['titre']} {f['texte']}"))
            longueurs.append(compte.total())
            for mot, n in compte.items():
                self.index[mot].append((i, n))
        moyenne = sum(longueurs) / len(longueurs)
        self.normes = [1.2 * (0.25 + 0.75 * longueur / moyenne) for longueur in longueurs]

    def dense(self, vecteur, permis):
        notes = self.vecteurs @ vecteur
        return sorted(permis, key=lambda i: (-notes[i], i))

    def lexical(self, question, permis):
        notes = collections.Counter()
        for mot in dict.fromkeys(mots(question)):
            presents = self.index.get(mot, [])
            rarete = math.log(1 + (len(self.fragments) - len(presents) + 0.5) / (len(presents) + 0.5))
            for i, n in presents:
                if i in permis:
                    notes[i] += rarete * n * 2.2 / (n + self.normes[i])
        return sorted(notes, key=lambda i: (-notes[i], i))


CORPUS = {nom: Corpus(nom) for nom in ("naif", "structure")}
ENCODEUR = SentenceTransformer("/modeles/bge-m3", device="cpu")
JUGE = CrossEncoder("/modeles/bge-reranker-v2-m3", device="cpu", max_length=512)


def chercher(demande, equipes):
    question, k = demande["question"], demande.get("k", 5)
    if not isinstance(question, str) or not 1 <= len(question.strip()) <= 500 or not 1 <= k <= 20:
        raise ValueError("question ou k hors limites")
    corpus = CORPUS[demande.get("corpus", "structure")]
    # Le découpage naïf a perdu les équipes : il ne sert qu'à la mesure, avec un jeton qui a tous les droits.
    permis = {i for i, f in enumerate(corpus.fragments) if "*" in equipes or f["equipe"] in equipes}
    with VERROU, torch.inference_mode():
        ordre = corpus.dense(ENCODEUR.encode(question, normalize_embeddings=True), permis)
        if demande.get("mode", "hybride") == "hybride":
            rangs = collections.Counter()
            for liste in (ordre[:20], corpus.lexical(question, permis)[:20]):
                for rang, i in enumerate(liste, 1):
                    rangs[i] += 1 / (60 + rang)
            ordre = sorted(rangs, key=lambda i: (-rangs[i], i))
        notes = {}
        if demande.get("reclasser"):
            candidats = ordre[:10]
            paires = [(question, f"{corpus.fragments[i]['titre']}\n{corpus.fragments[i]['texte']}") for i in candidats]
            notes = dict(zip(candidats, JUGE.predict(paires).tolist())) if paires else {}
            ordre = sorted(candidats, key=lambda i: (-notes[i], i))
    return [{c: corpus.fragments[i][c] for c in ("id", "source", "titre", "texte")} | {"note": notes.get(i)} for i in ordre[:k]]


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def repondre(self, code, corps):
        octets = json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(octets)))
        self.end_headers()
        self.wfile.write(octets)

    def do_GET(self):
        self.repondre(200 if self.path == "/sante" else 404, {})

    def do_POST(self):
        recu = (self.headers.get("Authorization") or "").removeprefix("Bearer ").encode()
        equipes = next((e for jeton, e in JETONS.items() if hmac.compare_digest(jeton.encode(), recu)), None)
        if equipes is None:
            return self.repondre(401, {"erreur": "jeton inconnu"})
        if self.path != "/chercher":
            return self.repondre(404, {"erreur": "route inconnue"})
        try:
            demande = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            self.repondre(200, {"passages": chercher(demande, equipes)})
        except (KeyError, TypeError, ValueError) as erreur:
            self.repondre(400, {"erreur": f"demande invalide ({type(erreur).__name__})"})

    def log_message(self, *_):
        pass                                    # Les questions restent hors des journaux.


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("", 8000), Gestionnaire).serve_forever()

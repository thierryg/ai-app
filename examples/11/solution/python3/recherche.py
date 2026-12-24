"""Moteur de recherche hybride : exacte par le sens, BM25 par les mots, fusion RRF, et Qdrant pour passer à l'échelle.

python3 recherche.py DOSSIER              une requête JSON par ligne sur l'entrée standard
python3 recherche.py DOSSIER indexer      remplit la collection Qdrant désignée par QDRANT_URL
"""
import array
import collections
import hashlib
import json
import math
import os
import pathlib
import re
import sys
import unicodedata
import urllib.error
import urllib.request

K1, B, RRF, PROFONDEUR = 1.2, 0.75, 60, 20


class Erreur(Exception):
    pass


def mots(texte):
    """Minuscules, sans accents, suites de lettres et de chiffres. La même fonction pour le corpus et la question."""
    texte = unicodedata.normalize("NFD", texte.lower().replace("œ", "oe").replace("æ", "ae"))
    return re.findall(r"[a-z0-9]+", "".join(c for c in texte if not unicodedata.combining(c)))


def normaliser(vecteur):
    longueur = math.sqrt(math.fsum(x * x for x in vecteur))
    if not longueur or not math.isfinite(longueur):
        raise Erreur("vecteur")
    return [x / longueur for x in vecteur]


class Moteur:
    def __init__(self, dossier):
        self.fragments = [json.loads(l) for l in (dossier / "corpus.jsonl").read_text("utf-8").splitlines()]
        brut = array.array("f", (dossier / "corpus.f32").read_bytes())
        if sys.byteorder == "big":
            brut.byteswap()
        self.dimension = len(brut) // len(self.fragments)
        self.vecteurs = [normaliser(brut[i:i + self.dimension]) for i in range(0, len(brut), self.dimension)]

        sacs = [collections.Counter(mots(f["titre"] + "\n" + f["texte"])) for f in self.fragments]
        tailles = [s.total() for s in sacs]
        moyenne = sum(tailles) / len(tailles)
        self.normes = [K1 * (1 - B + B * t / moyenne) for t in tailles]
        self.index = collections.defaultdict(list)          # mot : [(fragment, occurrences)]
        for i, sac in enumerate(sacs):
            for mot, n in sac.items():
                self.index[mot].append((i, n))

    def classer(self, notes, k):
        """notes : {fragment: score}. À score égal, l'identifiant décide : l'ordre ne dépend pas du hasard."""
        return sorted(notes.items(), key=lambda n: (-n[1], self.fragments[n[0]]["id"]))[:k]

    def permis(self, filtre):
        return {i for i, f in enumerate(self.fragments) if all(f.get(c) == v for c, v in filtre.items())}

    def exacte(self, vecteur, permis, k):
        requete = self.valider(vecteur)
        return self.classer({i: math.sumprod(requete, self.vecteurs[i]) for i in permis}, k)

    def bm25(self, question, permis, k):
        notes = collections.defaultdict(float)
        for mot in dict.fromkeys(mots(question)):           # Chaque mot une seule fois, dans l'ordre.
            presents = self.index.get(mot, ())
            rarete = math.log(1 + (len(self.fragments) - len(presents) + 0.5) / (len(presents) + 0.5))
            for i, n in presents:
                if i in permis:
                    notes[i] += rarete * n * (K1 + 1) / (n + self.normes[i])
        return self.classer(notes, k)

    def hybride(self, question, vecteur, permis, k):
        notes = collections.defaultdict(float)
        for liste in (self.exacte(vecteur, permis, PROFONDEUR), self.bm25(question, permis, PROFONDEUR)):
            for rang, (i, _) in enumerate(liste, 1):
                notes[i] += 1 / (RRF + rang)
        return self.classer(notes, k)

    def valider(self, vecteur):
        if not isinstance(vecteur, list) or len(vecteur) != self.dimension \
                or not all(type(x) in (int, float) for x in vecteur):
            raise Erreur("vecteur")
        return normaliser(vecteur)


# --- Qdrant, par son API HTTP ---------------------------------------------------------------------

def qdrant(methode, chemin, corps):
    requete = urllib.request.Request(os.environ.get("QDRANT_URL", "") + chemin, json.dumps(corps).encode(), method=methode,
                                     headers={"Content-Type": "application/json", "api-key": os.environ.get("QDRANT_API_KEY", "")})
    try:
        with urllib.request.urlopen(requete, timeout=30) as reponse:
            return json.load(reponse)["result"]
    except urllib.error.HTTPError as erreur:
        if methode == "PUT" and erreur.code == 409:         # La collection existe déjà.
            return None
        raise Erreur("qdrant") from erreur
    except (OSError, ValueError, KeyError, TypeError) as erreur:
        raise Erreur("qdrant") from erreur


def collection():
    return "/collections/" + os.environ.get("COLLECTION", "fragments")


def indexer(moteur):
    qdrant("PUT", collection(), {"vectors": {"size": moteur.dimension, "distance": "Cosine"}})
    # L'index du filtre avant les points : le graphe en tient alors compte.
    qdrant("PUT", collection() + "/index?wait=true", {"field_name": "equipe", "field_schema": "keyword"})
    points = [{"id": numero(f["id"]), "vector": v, "payload": f} for f, v in zip(moteur.fragments, moteur.vecteurs)]
    for i in range(0, len(points), 64):
        qdrant("PUT", collection() + "/points?wait=true", {"points": points[i:i + 64]})
    return len(points)


def numero(identifiant):
    """Qdrant veut un UUID. On le tire de l'identifiant : réindexer remplace, sans jamais ajouter."""
    h = hashlib.sha256(identifiant.encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def chercher_qdrant(moteur, requete, k):
    corps = {"query": moteur.valider(requete.get("vecteur")), "limit": k, "with_payload": ["id"]}
    if requete.get("filtre"):
        corps["filter"] = {"must": [{"key": c, "match": {"value": v}} for c, v in requete["filtre"].items()]}
    if "ef" in requete:
        corps["params"] = {"hnsw_ef": requete["ef"]}
    try:
        return [(p["payload"]["id"], p["score"]) for p in qdrant("POST", collection() + "/points/query", corps)["points"]]
    except (KeyError, TypeError) as erreur:
        raise Erreur("qdrant") from erreur


# --- Une requête par ligne ------------------------------------------------------------------------

def repondre(moteur, ligne):
    try:
        requete = json.loads(ligne)
    except ValueError:
        raise Erreur("json") from None
    if not isinstance(requete, dict):
        raise Erreur("json")
    mode, k, question = requete.get("mode"), requete.get("k", 5), requete.get("question")
    if mode not in ("exacte", "bm25", "hybride", "qdrant"):
        raise Erreur("mode")
    if type(k) is not int or not 1 <= k <= 100:
        raise Erreur("k")
    if mode in ("bm25", "hybride") and not isinstance(question, str):
        raise Erreur("question")
    if mode == "qdrant":
        return chercher_qdrant(moteur, requete, k)
    permis = moteur.permis(requete.get("filtre", {}))
    if mode == "exacte":
        trouves = moteur.exacte(requete.get("vecteur"), permis, k)
    elif mode == "bm25":
        trouves = moteur.bm25(question, permis, k)
    else:
        trouves = moteur.hybride(question, requete.get("vecteur"), permis, k)
    return [(moteur.fragments[i]["id"], score) for i, score in trouves]


def principal(arguments):
    if len(arguments) not in (1, 2) or arguments[1:] not in ([], ["indexer"]):
        sys.exit("Usage : recherche DOSSIER [indexer]")
    moteur = Moteur(pathlib.Path(arguments[0]))
    if len(arguments) == 2:
        try:
            print(json.dumps({"indexes": indexer(moteur)}))
        except Erreur as erreur:
            sys.exit(f"Erreur : {erreur}")
        return
    for ligne in sys.stdin:
        try:
            reponse = {"resultats": [{"id": i, "score": round(s, 6)} for i, s in repondre(moteur, ligne)]}
        except Erreur as erreur:
            reponse = {"erreur": str(erreur)}
        print(json.dumps(reponse), flush=True)


if __name__ == "__main__":
    principal(sys.argv[1:])

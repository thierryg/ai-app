"""API de recherche : vérifie le jeton, encode, interroge Qdrant des deux façons, fusionne, reclasse si on le demande."""
import hmac
import http.server
import json
import os
import time
import urllib.parse

from commun import ALIAS, ENCODEUR, QDRANT, Panne, appeler, creux

JETONS = json.loads(os.environ["JETONS"])


class Refus(Exception):
    def __init__(self, code, raison):
        super().__init__(raison)
        self.code = code


def equipes(entete):
    """Les équipes viennent du jeton, jamais de la requête : sinon chacun choisirait ses droits."""
    recu = (entete or "").removeprefix("Bearer ").encode()
    for jeton, liste in JETONS.items():
        if hmac.compare_digest(jeton.encode(), recu):
            return liste
    raise Refus(401, "jeton inconnu")


def chercher(question, droits, reclasser):
    etapes, depart, degrade = {}, time.perf_counter(), []

    def marquer(nom):
        nonlocal depart
        etapes[nom], depart = round((time.perf_counter() - depart) * 1000), time.perf_counter()

    filtre = {"must": [{"key": "equipe", "match": {"any": droits}}]}
    listes = [{"query": creux(question, question=True), "using": "mots", "limit": 20, "filter": filtre}]
    try:
        vecteur = appeler(f"{ENCODEUR}/encoder", {"textes": [question]}, delai=5)["vecteurs"][0]
        listes.append({"query": vecteur, "using": "sens", "limit": 20, "filter": filtre})
    except Panne:
        degrade.append("sens")          # Sans encodeur, la recherche par mots répond encore.
    marquer("encoder")
    # Qdrant compte les rangs à partir de 0 : k = 61 donne 1 / (60 + rang).
    corps = {"prefetch": listes, "query": {"rrf": {"k": 61}}, "limit": 10,
             "with_payload": ["id", "source", "titre", "texte"]}
    adresse = f"{QDRANT}/collections/{ALIAS}/points/query"
    points = appeler(adresse, corps, delai=5)["result"]["points"]
    resultats = [p["payload"] | {"score": p["score"]} for p in points]
    marquer("chercher")
    if reclasser and resultats:
        try:
            textes = [r["titre"] + "\n" + r["texte"] for r in resultats]
            notes = appeler(f"{ENCODEUR}/reclasser", {"question": question, "textes": textes}, delai=30)["notes"]
            resultats = sorted(({**r, "score": n} for r, n in zip(resultats, notes)), key=lambda r: -r["score"])
        except Panne:
            degrade.append("reranking")
        marquer("reclasser")
    return {"resultats": resultats[:5], "degrade": degrade, "etapes_ms": etapes}


class Gestionnaire(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        adresse = urllib.parse.urlsplit(self.path)
        parametres = dict(urllib.parse.parse_qsl(adresse.query))
        try:
            if adresse.path != "/recherche":
                raise Refus(404, "route inconnue")
            droits = equipes(self.headers.get("Authorization"))
            question = parametres.get("q", "").strip()
            if not 1 <= len(question) <= 500:
                raise Refus(400, "q : de 1 à 500 caractères")
            code, corps = 200, chercher(question, droits, parametres.get("reclasser") == "1")
        except Refus as refus:
            code, corps = refus.code, {"erreur": str(refus)}
        except Panne as panne:
            print(panne, flush=True)    # Le détail reste dans nos journaux.
            code, corps = 503, {"erreur": "recherche indisponible"}
        octets = json.dumps(corps, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(octets)))
        self.end_headers()
        self.wfile.write(octets)

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    http.server.ThreadingHTTPServer(("", 8000), Gestionnaire).serve_forever()

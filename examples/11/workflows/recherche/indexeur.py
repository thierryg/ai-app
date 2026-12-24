"""Met l'index au niveau du corpus : encode ce qui a changé, retire ce qui a disparu, puis publie l'index.

python3 indexeur.py [--sans SOURCE]     --sans : fait comme si cette source avait disparu
"""
import argparse
import hashlib
import json
import os
import pathlib
import time

from commun import ALIAS, ENCODEUR, QDRANT, VERSION, Panne, appeler, creux

COLLECTION = f"{ALIAS}-{VERSION}"
BASE = f"{QDRANT}/collections/{COLLECTION}"


def preparer():
    """Crée la collection une seule fois. Les index de filtres viennent avant les points."""
    if appeler(f"{BASE}/exists", methode="GET")["result"]["exists"]:
        return
    appeler(BASE, {"vectors": {"sens": {"size": 1024, "distance": "Cosine"}},
                   "sparse_vectors": {"mots": {"modifier": "idf"}}}, "PUT")
    for champ in ("equipe", "source"):
        appeler(f"{BASE}/index?wait=true", {"field_name": champ, "field_schema": "keyword"}, "PUT")


def presents():
    """Les points déjà indexés et l'empreinte de leur contenu, page après page."""
    connus, suite = {}, None
    while True:
        page = appeler(f"{BASE}/points/scroll", {"limit": 500, "with_payload": ["empreinte"], "offset": suite})["result"]
        connus |= {p["id"]: p["payload"]["empreinte"] for p in page["points"]}
        if not (suite := page["next_page_offset"]):
            return connus


def uuid(texte):
    h = hashlib.sha256(texte.encode()).hexdigest()
    return f"{h[:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def principal():
    analyseur = argparse.ArgumentParser()
    analyseur.add_argument("--sans", default="")
    options = analyseur.parse_args()
    debut = time.monotonic()
    voulus = {}
    for ligne in pathlib.Path(os.environ.get("CORPUS", "/corpus/corpus.jsonl")).read_text("utf-8").splitlines():
        fragment = json.loads(ligne)
        if fragment["source"] != options.sans:
            voulus[uuid(fragment["id"])] = fragment | {"empreinte": hashlib.sha256(ligne.encode()).hexdigest()[:16]}
    preparer()
    connus = presents()
    a_encoder = [(i, f) for i, f in voulus.items() if connus.get(i) != f["empreinte"]]
    for n in range(0, len(a_encoder), 32):
        lot = a_encoder[n:n + 32]
        textes = [f["titre"] + "\n" + f["texte"] for _, f in lot]
        vecteurs = appeler(f"{ENCODEUR}/encoder", {"textes": textes}, delai=600)["vecteurs"]
        points = [{"id": i, "vector": {"sens": v, "mots": creux(t)}, "payload": f} for (i, f), v, t in zip(lot, vecteurs, textes)]
        appeler(f"{BASE}/points?wait=true", {"points": points}, "PUT")
    disparus = [i for i in connus if i not in voulus]
    if disparus:
        appeler(f"{BASE}/points/delete?wait=true", {"points": disparus})
    # Le service interroge l'alias : le passage d'une version à l'autre est instantané.
    appeler(f"{QDRANT}/collections/aliases", {"actions": [{"create_alias": {"collection_name": COLLECTION, "alias_name": ALIAS}}]})
    total = appeler(f"{BASE}/points/count", {"exact": True})["result"]["count"]
    print(json.dumps({"encodes": len(a_encoder), "retires": len(disparus), "total": total, "secondes": round(time.monotonic() - debut, 1)}))


if __name__ == "__main__":
    try:
        principal()
    except Panne as panne:
        raise SystemExit(f"Erreur : {panne}")

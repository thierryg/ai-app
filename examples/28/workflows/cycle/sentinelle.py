"""Nos fichiers n'ont pas bougé. Et le fournisseur ?

    python3 sentinelle.py [--memoriser]     rejoue vingt questions fixes et compare aux réponses gardées

Mêmes demandes, au bit près, réponses différentes : le changement est de l'autre côté.
"""
import json
import sys

from commun import ESPACE, lire_version, relais

TEMOIN, PLACE = ESPACE / "temoin", 20


def main():
    etat, journal = TEMOIN / "etat.json", TEMOIN / "journal.jsonl"
    if "--memoriser" in sys.argv:
        stable = json.loads((ESPACE / "etat.json").read_text(encoding="utf-8"))["stable"]
        TEMOIN.mkdir(exist_ok=True)
        journal.unlink(missing_ok=True)
        etat.write_text(json.dumps({"stable": stable, "canari": None, "part": 0}))
        cas = [json.loads(l) for l in lire_version(stable)["pieces"]["jeu"].splitlines()][:PLACE]
        r = relais([{"question": c["question"], "utilisateur": "sentinelle"} for c in cas], etat, journal)
        print(f"{len(r)} réponses gardées, version {stable}")
        return 0
    traces = [json.loads(l)["trace"] for l in journal.read_text(encoding="utf-8").splitlines()]
    r = [x for x in relais([{"rejouer": t} for t in traces], etat, journal) if "erreur" not in x]
    if not r or not all(x["meme_demande"] for x in r):
        print("rejeu impossible : la demande n'a pas pu être reconstruite")
        return 2
    autres = [x for x in r if not x["meme_reponse"]]
    noms = sum(not x["meme_modele"] for x in r)
    print(f"{len(r)} rejeux : {len(autres)} réponses différentes, {noms} noms de modèle différents")
    if autres:
        print(f"   avant : {autres[0]['avant']}\n   après : {autres[0]['apres']}")
    return int(len(autres) > len(r) * 0.1 or noms > 0)


if __name__ == "__main__":
    sys.exit(main())

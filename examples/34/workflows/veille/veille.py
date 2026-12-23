"""Workflow de veille : relever, comparer, faire valider par une personne, publier.

    python3 veille.py relever  CATALOGUE DOSSIER            interroge la forge avec l'observatoire
    python3 veille.py proposer CATALOGUE DOSSIER            prépare la proposition à relire
    python3 veille.py decider  DOSSIER NOM accepter|refuser enregistre une décision humaine
    python3 veille.py publier  CATALOGUE DOSSIER            écrit le nouveau catalogue

Chaque étape lit et écrit un fichier de DOSSIER : on peut arrêter, relire et reprendre.
La variable OBSERVATOIRE donne la commande de l'atelier, dans le langage de votre choix.
"""
import json
import os
import pathlib
import shlex
import subprocess
import sys

DEFAUT = f"{sys.executable} {pathlib.Path(__file__).parents[2] / 'solution/python3/observatoire.py'}"


def lire(chemin):
    return json.loads(pathlib.Path(chemin).read_text())


def ecrire(chemin, contenu):
    """Écrit à côté puis renomme : un arrêt brutal ne laisse jamais un fichier à moitié écrit."""
    provisoire = pathlib.Path(f"{chemin}.tmp")
    provisoire.write_text(json.dumps(contenu, ensure_ascii=False, indent=1) + "\n")
    provisoire.replace(chemin)


def relever(catalogue, dossier):
    dossier.mkdir(parents=True, exist_ok=True)
    commande = shlex.split(os.environ.get("OBSERVATOIRE", DEFAUT)) + ["veiller", str(catalogue)]
    retour = subprocess.run(commande, stdout=subprocess.PIPE, text=True)
    if retour.returncode not in (0, 1, 3):
        print(f"relevé impossible, code {retour.returncode}", file=sys.stderr)
        return 2  # Surtout pas 1, qui signifie « changement détecté ».
    ecrire(dossier / "releve.json", json.loads(retour.stdout))
    return retour.returncode


def proposer(catalogue, dossier):
    releve, notes = lire(dossier / "releve.json"), {f["nom"]: f for f in lire(catalogue)}
    propositions = {c["nom"]: {**c, "source": notes[c["nom"]]["depot"], "decision": None} for c in releve["changements"]}
    ecrire(dossier / "propositions.json", propositions)
    for p in propositions.values():
        print(f"{p['nom']} : {p['avant']} -> {p['apres']}  ({p['source']})")
    print(f"{len(propositions)} à valider, {len(releve['non_verifies'])} non vérifié(s)")


def decider(dossier, nom, decision):
    propositions = lire(dossier / "propositions.json")
    if nom not in propositions or decision not in ("accepter", "refuser"):
        sys.exit("proposition ou décision inconnue")
    propositions[nom]["decision"] = decision
    ecrire(dossier / "propositions.json", propositions)


def publier(catalogue, dossier):
    propositions = lire(dossier / "propositions.json")
    attente = [nom for nom, p in propositions.items() if p["decision"] is None]
    if attente:
        sys.exit(f"décision manquante : {', '.join(attente)}")
    fiches = lire(catalogue)
    for fiche in fiches:
        proposition = propositions.get(fiche["nom"])
        if proposition and proposition["decision"] == "accepter":
            fiche["etat"] = proposition["apres"]
    ecrire(dossier / "catalogue.json", fiches)


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["relever", catalogue, dossier]:
            sys.exit(relever(catalogue, pathlib.Path(dossier)))
        case ["proposer", catalogue, dossier]:
            proposer(catalogue, pathlib.Path(dossier))
        case ["decider", dossier, nom, decision]:
            decider(pathlib.Path(dossier), nom, decision)
        case ["publier", catalogue, dossier]:
            publier(catalogue, pathlib.Path(dossier))
        case _:
            sys.exit(__doc__)

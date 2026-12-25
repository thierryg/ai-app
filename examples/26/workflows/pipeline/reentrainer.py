"""6. Réentraîner SOUS CONTRÔLE. Le programme prépare, contrôle, compare. Il ne met rien en production.

    python3 reentrainer.py [--depuis JOUR] [--derniere-promotion JOUR]
"""
import argparse
import json
import pathlib
import re
import subprocess
import sys

from commun import PARAMETRES, SORTIES
from prevoir import HORIZON

PARAMS = pathlib.Path("params.yaml")


def lancer(*mots):
    print("$", *mots, flush=True)
    return subprocess.run(mots, check=False).returncode


def regler(texte, bloc, cle, valeur):
    """Change une seule valeur, et garde les commentaires : ce fichier est lu par des humains."""
    texte, n = re.subn(rf"(?ms)(^{bloc}:.*?^  {cle}: )\S+", rf"\g<1>{valeur}", texte, count=1)
    if n != 1:
        sys.exit(f"réglage introuvable : {bloc}.{cle}")
    return texte


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--depuis", type=int, default=PARAMETRES["donnees"]["debut"])
    a.add_argument("--derniere-promotion", type=int, default=0)
    o = a.parse_args()
    constat = json.loads((SORTIES / "surveillance.json").read_text(encoding="utf-8"))
    jour = constat["jour"]
    if constat["decision"] != "réentraîner":
        sys.exit(f"rien à réentraîner. Décision de la surveillance : {constat['decision']}")
    if jour - o.derniere_promotion < PARAMETRES["reentrainement"]["repos"]:
        sys.exit("trop tôt : le dernier modèle n'a pas encore pu être jugé")
    if subprocess.run(("git", "status", "--porcelain"), capture_output=True, text=True, check=True).stdout:
        sys.exit("refusé : validez d'abord vos changements dans Git, un échec les effacerait")
    apres = PARAMS.read_text(encoding="utf-8")
    # Le test doit parler du monde NOUVEAU : dix jours récents, et tout le reste pour apprendre.
    for bloc, cle, valeur in (("donnees", "fin", jour), ("donnees", "debut", o.depuis), ("donnees", "monde", constat["monde"]), ("decoupe", "test", 10)):
        apres = regler(apres, bloc, cle, valeur)
    PARAMS.write_text(apres, encoding="utf-8")
    if lancer("dvc", "repro", "-q") or json.loads((SORTIES / "mesures.json").read_text(encoding="utf-8"))["verdict"] != "accepté":
        mesures = json.loads((SORTIES / "mesures.json").read_text(encoding="utf-8"))
        print("le nouveau modèle ne passe pas la barrière :", *mesures["fautes"], sep="\n   ")
        lancer("git", "checkout", "-q", "--", "params.yaml", "dvc.lock", "sorties")
        lancer("dvc", "checkout", "-q")
        sys.exit("retour à l'état d'avant. Le champion reste en service. En attendant, suivez la règle de trois.")
    lancer("git", "add", "params.yaml", "dvc.lock", "sorties")
    lancer("git", "commit", "-qm", f"Réentraînement au jour {jour} : rôles oubliés {', '.join(constat['roles_oublies'])} (horizon {HORIZON} jours)")
    if lancer(sys.executable, "registre.py", "enregistrer") or lancer(sys.executable, "registre.py", "promouvoir", "preprod"):
        sys.exit(1)
    print("Prêt en préproduction. La production attend une personne :\n   python3 registre.py promouvoir prod --par VOTRE_NOM")

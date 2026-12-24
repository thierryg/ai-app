"""Relire un dossier de conformité comme on relit du code. Le programme vérifie la FORME ; une personne juge le FOND.

python3 controler.py dossier/ [--date 2027-01-15] [--racine .]          code 0 : rien à signaler, 1 : des écarts, 2 : dossier illisible

dossier/registre.json    les systèmes : rôle, classe, justification, responsable, date de revue
dossier/risques.json     les risques : gravité, contrôle, preuve, reste, décision
Une preuve est une adresse https, ou un fichier du dossier ou du dépôt (--racine).
"""
import argparse
import datetime
import json
import pathlib
import sys

CLASSES = {"interdit", "haut risque", "exception", "transparence", "minimal"}
ROLES = {"fournisseur", "déployeur", "fournisseur et déployeur"}
TEXTES = {"finalite": 20, "justification": 30, "responsable": 3}   # champ : longueur en dessous de laquelle personne n'a réfléchi
VIDES = {"", "à définir", "a definir", "tbd", "n/a", "non applicable", "l'équipe", "tout le monde", "voir avec le juridique"}


def vide(x):
    return not isinstance(x, str) or x.strip().lower() in VIDES


def date(x):
    try:
        return datetime.date.fromisoformat(x)
    except (TypeError, ValueError):
        return None


def controler_systeme(s, jour):
    nom = s.get("nom", "système sans nom")
    for champ, mini in TEXTES.items():
        if vide(s.get(champ)) or len(s[champ]) < mini:
            yield nom, f"« {champ} » est absent, ou ne dit rien"
    if s.get("role") not in ROLES:
        yield nom, "rôle inconnu : fournisseur, déployeur, ou les deux"
    if s.get("classe") not in CLASSES:
        yield nom, "classe inconnue"
    if s.get("classe") == "interdit":
        yield nom, "pratique interdite : on arrête, on ne documente pas"
    if s.get("classe") == "exception" and s.get("profilage") is not False:
        yield nom, "exception de l'article 6(3) sans dire que le système ne fait aucun profilage"
    if s.get("classe") == "haut risque" and not s.get("controle_humain"):
        yield nom, "haut risque sans contrôle humain nommé"
    if s.get("donnees_personnelles") is not False and not s.get("duree_conservation_jours"):
        yield nom, "données personnelles sans durée de conservation"
    revue = date(s.get("prochaine_revue"))
    if not revue:
        yield nom, "aucune date de revue"
    elif revue < jour:
        yield nom, f"revue dépassée depuis le {revue}"


def trouver(preuve, *racines):
    """Le fichier de preuve, ou None. « ../../etc/passwd » n'est pas une preuve."""
    for racine in racines:
        chemin = (racine / preuve).resolve()
        if chemin.is_relative_to(racine.resolve()) and chemin.is_file():
            return chemin
    return None


def controler_risque(r, systemes, racines, jour):
    nom = r.get("id", "risque sans numéro")
    if r.get("systeme") not in systemes:
        yield nom, "rattaché à aucun système du registre"
    if r.get("gravite") not in (1, 2, 3, 4):
        yield nom, "gravité de 1 à 4"
    if vide(r.get("controle")):
        yield nom, "aucun contrôle"
    preuve = r.get("preuve")
    if vide(preuve):
        yield nom, "un contrôle sans preuve est une intention"
    elif not preuve.startswith("https://") and not trouver(preuve, *racines):
        yield nom, f"preuve introuvable : {preuve}"
    if vide(r.get("reste")):
        yield nom, "ce qui reste n'est pas écrit"
    if vide(r.get("accepte_par")):
        yield nom, "personne n'a accepté ce qui reste"
    if r.get("gravite") == 4 and r.get("etat") != "réduit" and not date(r.get("echeance")):
        yield nom, "gravité 4, non réduit, sans échéance"
    if (echeance := date(r.get("echeance"))) and echeance < jour and r.get("etat") != "réduit":
        yield nom, f"échéance dépassée depuis le {echeance}"


def lire(dossier):
    return [json.loads((pathlib.Path(dossier) / nom).read_text(encoding="utf-8")) for nom in ("registre.json", "risques.json")]


def controler(dossier, jour, racine="."):
    registre, risques = lire(dossier)
    noms = [s.get("nom") for s in registre]
    ecarts = [(n, "ce nom apparaît deux fois") for n in sorted({n for n in noms if n and noms.count(n) > 1})]
    for s in registre:
        ecarts += controler_systeme(s, jour)
    for r in risques:
        ecarts += controler_risque(r, noms, (pathlib.Path(dossier), pathlib.Path(racine)), jour)
    concernes = {r.get("systeme") for r in risques}
    ecarts += [(n, "aucun risque écrit : c'est rarement vrai") for n in noms if n not in concernes]
    return ecarts, len(registre), len(risques)


if __name__ == "__main__":
    options = argparse.ArgumentParser()
    options.add_argument("dossier")
    options.add_argument("--date", type=datetime.date.fromisoformat, default=datetime.date.today())
    options.add_argument("--racine", default=".")
    choix = options.parse_args()
    try:
        ecarts, systemes, risques = controler(choix.dossier, choix.date, choix.racine)
    except (OSError, ValueError, AttributeError, TypeError) as e:
        print("dossier illisible :", e, file=sys.stderr)
        sys.exit(2)
    for nom, faute in ecarts:
        print(f"ÉCART  {nom} : {faute}")
    print(f"{systemes} systèmes, {risques} risques, {len(ecarts)} écarts de forme. Le fond reste à lire.")
    sys.exit(bool(ecarts))

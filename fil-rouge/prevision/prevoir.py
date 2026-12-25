"""Le service de prévision : une demande par ligne, une réponse par ligne, puis un bilan.

    MODELE=modele.json python3 prevoir.py < demandes.jsonl
"""
import bisect
import json
import math
import os
import struct
import sys

SEUIL, HORIZON, FENETRE = 90.0, 7, 8
ROLES = ("base", "journaux", "sauvegardes", "fichiers")
NOMS = ("utilise", "pente_1", "pente_7", "hausse_max", "ecrit_pct", "projection") + tuple(f"role_{r}" for r in ROLES)
PLANCHER, ASSEZ, PSI_ALERTE, REFUS_ALERTE = 1e-4, 200, 0.25, 0.05


class Refus(Exception):
    """La demande ne respecte pas le contrat. Un refus vaut mieux qu'une prévision fausse."""


def nombre(objet, cle, entier=False):
    v = objet.get(cle)
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or (entier and v != int(v)):
        raise Refus("champ")
    return float(v)


def lire(ligne):
    """Du texte à une demande vérifiée : (disque, rôle, capacité, 8 derniers jours). Le premier défaut trouvé est annoncé."""
    def interdit(_):
        raise ValueError
    try:
        d = json.loads(ligne, parse_constant=interdit)
    except (ValueError, RecursionError):
        raise Refus("json") from None
    if not isinstance(d, dict):
        raise Refus("json")
    mesures = d.get("mesures")
    if not (isinstance(d.get("disque"), str) and d["disque"] and isinstance(d.get("role"), str) and isinstance(mesures, list)
            and all(isinstance(m, dict) for m in mesures)):
        raise Refus("champ")
    capacite = nombre(d, "capacite_gio")
    m = [(nombre(x, "jour", True), nombre(x, "utilise_pct"), nombre(x, "ecrit_gio")) for x in mesures]
    if d["role"] not in ROLES:
        raise Refus("role")
    if len(m) < FENETRE:
        raise Refus("historique")
    m = m[-FENETRE:]
    if any(b[0] != a[0] + 1 for a, b in zip(m, m[1:])):
        raise Refus("trou")
    if capacite <= 0 or any(not 0 <= u <= 100 or e < 0 for _, u, e in m):
        raise Refus("valeur")
    if all(u <= 1 for _, u, _ in m):       # 0,83 au lieu de 83 : possible sur le papier, presque toujours une erreur d'unité.
        raise Refus("unite")
    return d["disque"], d["role"], capacite, m


def variables(role, capacite, m):
    u = [x[1] for x in m]
    hausses = [b - a for a, b in zip(u, u[1:])]
    ecrit = sum(x[2] for x in m[1:]) / (FENETRE - 1) * 100 / capacite
    return [u[-1], hausses[-1], (u[-1] - u[0]) / (FENETRE - 1), max(hausses), ecrit, u[-1] + HORIZON * ecrit] + [float(role == r) for r in ROLES]


def simple(x):
    """scikit-learn compare des nombres de 32 bits. Refaire la même chose, ou se tromper au bord d'un seuil."""
    try:
        return struct.unpack("f", struct.pack("f", x))[0]
    except OverflowError:
        return math.copysign(math.inf, x)


def probabilite(modele, x):
    x = [simple(v) for v in x]
    somme = modele["depart"]
    for a in modele["arbres"]:
        n = 0
        while a["variable"][n] >= 0:
            n = a["gauche"][n] if x[a["variable"][n]] <= a["seuil"][n] else a["droite"][n]
        somme += modele["pas"] * a["valeur"][n]
    return 1 / (1 + math.exp(-somme)) if somme >= 0 else math.exp(somme) / (1 + math.exp(somme))


def psi(attendu, compte):
    total = sum(compte)
    ecart = 0.0
    for a, c in zip(attendu, compte):
        a, r = max(a, PLANCHER), max(c / total, PLANCHER)
        ecart += (r - a) * math.log(r / a)
    return ecart


def charger(chemin):
    with open(chemin, encoding="utf-8") as f:
        modele = json.load(f)
    if modele["format"] != 1 or tuple(modele["variables"]) != NOMS:
        raise ValueError("ce modèle attend d'autres variables que ce programme")
    for a in modele["arbres"]:             # Un fichier abîmé ou piégé ne doit ni lire hors du tableau, ni tourner sans fin.
        taille = len(a["variable"])
        if not taille or any(len(a[c]) != taille for c in ("seuil", "gauche", "droite", "valeur")):
            raise ValueError("arbre incomplet")
        for n, v in enumerate(a["variable"]):
            if v >= len(NOMS) or (v >= 0 and not (n < a["gauche"][n] < taille and n < a["droite"][n] < taille)):
                raise ValueError("arbre impossible : un nœud renvoie en arrière ou hors du tableau")
    return modele


def principal(entree, sortie, modele):
    lues, acceptees, alertes, refus = 0, 0, 0, {}
    comptes = {nom: [0] * len(r["parts"]) for nom, r in modele["reference"].items()}

    def ecrire(objet):
        print(json.dumps(objet, ensure_ascii=False), file=sortie, flush=True)
    for ligne in entree:
        if not ligne.strip():
            continue
        lues += 1
        try:
            disque, role, capacite, m = lire(ligne)
        except Refus as r:
            refus[str(r)] = refus.get(str(r), 0) + 1
            ecrire({"refus": str(r), "ligne": lues})
            continue
        x = variables(role, capacite, m)
        p = probabilite(modele, x)
        acceptees += 1
        alertes += p >= modele["seuil"]
        for nom, r in modele["reference"].items():
            comptes[nom][bisect.bisect_left(r["bornes"], x[NOMS.index(nom)])] += 1
        ecrire({"disque": disque, "probabilite": p, "alerte": p >= modele["seuil"], "regle": x[NOMS.index("projection")] >= SEUIL, "version": modele["version"]})
    derive = {nom: psi(r["parts"], comptes[nom]) for nom, r in modele["reference"].items()} if acceptees else {}
    etat = ("vide" if not lues else "contrat" if lues - acceptees > REFUS_ALERTE * lues else "trop_peu" if acceptees < ASSEZ
            else "derive" if max(derive.values(), default=0) >= PSI_ALERTE else "stable")
    ecrire({"bilan": {"lues": lues, "acceptees": acceptees, "alertes": alertes, "refus": refus, "psi": derive, "etat": etat, "version": modele["version"]}})


if __name__ == "__main__":
    try:
        le_modele = charger(os.environ.get("MODELE", "modele.json"))
    except (OSError, ValueError, KeyError, TypeError) as erreur:
        print(f"modèle refusé : {erreur}", file=sys.stderr)
        sys.exit(2)
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    sys.stdout.reconfigure(encoding="utf-8")
    principal(sys.stdin, sys.stdout, le_modele)

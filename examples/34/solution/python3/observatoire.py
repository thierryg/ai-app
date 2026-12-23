"""Observatoire : choisir un acteur selon un besoin, surveiller l'état des projets."""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

EXCLUS = ("archivé", "arrêté", "introuvable")


def lire(chemin):
    with open(chemin, encoding="utf-8") as fichier:
        return json.load(fichier)


def raison_d_ecart(fiche, besoin):
    if fiche["etat"] in EXCLUS:
        return f"état : {fiche['etat']}"
    if besoin["licence_libre"] and fiche["type_licence"] != "libre":
        return f"licence : {fiche['type_licence']}"
    notes = besoin["notes"].get(fiche["nom"], {})
    for critere in sorted(besoin["poids"]):
        if critere not in notes:
            return f"note absente : {critere}"
    return None


def choisir(fiches, besoin):
    retenus, ecartes = [], []
    poids, total = besoin["poids"], sum(besoin["poids"].values())
    for fiche in fiches:
        if fiche["couche"] != besoin["couche"]:
            continue
        raison = raison_d_ecart(fiche, besoin)
        if raison:
            ecartes.append({"nom": fiche["nom"], "raison": raison})
            continue
        somme = sum(p * besoin["notes"][fiche["nom"]][c] for c, p in poids.items())
        # Note en centièmes, arrondie en calcul entier : même résultat dans tous les langages.
        retenus.append({"nom": fiche["nom"], "note": (200 * somme + total) // (2 * total)})
    retenus.sort(key=lambda r: (-r["note"], r["nom"]))
    return {"retenus": retenus, "ecartes": ecartes}, 0 if retenus else 1


def interroger(base, depot, jeton):
    """Renvoie (code, corps). Le code 0 signifie : aucune réponse exploitable."""
    entetes = {"User-Agent": "observatoire", "Accept": "application/vnd.github+json"}
    if jeton:
        entetes["Authorization"] = f"Bearer {jeton}"
    try:
        with urllib.request.urlopen(urllib.request.Request(f"{base}/repos/{depot}", headers=entetes), timeout=10) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as erreur:
        return erreur.code, None
    except (OSError, ValueError):
        return 0, None


def etat_observe(corps, aujourd_hui, seuil):
    if corps["archived"]:
        return "archivé"
    age = aujourd_hui - datetime.date.fromisoformat(corps["pushed_at"][:10])
    return "peu actif" if age.days > seuil else "actif"


def veiller(fiches, base, jeton, aujourd_hui, seuil):
    bilan = {"changements": [], "deplaces": [], "non_verifies": [], "verifies": 0}
    quota_epuise = False
    for fiche in fiches:
        prefixe = "https://github.com/"
        if not (fiche["depot"] or "").startswith(prefixe):
            continue
        depot = fiche["depot"].removeprefix(prefixe)
        code, corps = (0, None) if quota_epuise else interroger(base, depot, jeton)
        quota_epuise = quota_epuise or code in (403, 429)
        if code not in (200, 404):
            bilan["non_verifies"].append(fiche["nom"])
            continue
        bilan["verifies"] += 1
        apres = "introuvable" if code == 404 else etat_observe(corps, aujourd_hui, seuil)
        if apres != fiche["etat"]:
            bilan["changements"].append({"nom": fiche["nom"], "avant": fiche["etat"], "apres": apres})
        if corps and corps["full_name"].lower() != depot.lower():
            bilan["deplaces"].append({"nom": fiche["nom"], "vers": corps["full_name"]})
    return bilan, 1 if bilan["changements"] else 3 if bilan["non_verifies"] else 0


def principal(arguments):
    try:
        match arguments:
            case ["choisir", catalogue, besoin]:
                resultat, code = choisir(lire(catalogue), lire(besoin))
            case ["veiller", catalogue]:
                jour = os.environ.get("AUJOURD_HUI") or datetime.date.today().isoformat()
                resultat, code = veiller(lire(catalogue), os.environ.get("GITHUB_API", "https://api.github.com"),
                                         os.environ.get("GITHUB_TOKEN", ""), datetime.date.fromisoformat(jour),
                                         int(os.environ.get("SEUIL_JOURS", "180")))
            case _:
                print("usage : observatoire choisir CATALOGUE BESOIN | veiller CATALOGUE", file=sys.stderr)
                return 2
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError) as erreur:
        print(f"entrée invalide : {type(erreur).__name__}", file=sys.stderr)
        return 2
    print(json.dumps(resultat, ensure_ascii=False, indent=1))
    return code


if __name__ == "__main__":
    sys.exit(principal(sys.argv[1:]))

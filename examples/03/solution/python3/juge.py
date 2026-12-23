"""Juge de déploiement : promouvoir, attendre ou revenir, d'après des mesures lues sur l'entrée standard."""
import json
import sys

CODES = {"promouvoir": 0, "revenir": 1, "attendre": 3}


def entier(objet, champ, minimum):
    valeur = objet[champ]
    if type(valeur) is not int or valeur < minimum:  # type() et non isinstance() : True est un entier pour Python.
        raise ValueError(f"{champ} : entier supérieur ou égal à {minimum} attendu")
    return valeur


def lire(texte):
    donnees = json.loads(texte)
    regles = [entier(donnees["regles"], c, m) for c, m in
              (("requetes_min", 1), ("erreurs_max_pour_mille", 0), ("lenteur_max_pour_cent", 100))]
    mesures = []
    for version in ("en_place", "candidate"):
        requetes, echecs, p95 = (entier(donnees[version], c, 0) for c in ("requetes", "echecs", "p95_ms"))
        if echecs > requetes:
            raise ValueError(f"{version} : plus d'échecs que de requêtes")
        mesures.append((requetes, echecs, p95))
    return regles, *mesures


def juger(regles, en_place, candidate):
    requetes_min, erreurs_max, lenteur_max = regles
    requetes, echecs, p95 = candidate
    # Ces échecs suffisent déjà à dépasser la limite, même si toutes les requêtes suivantes réussissent.
    if echecs * 1000 > erreurs_max * max(requetes, requetes_min):
        return "revenir", "erreurs"
    if requetes < requetes_min:
        return "attendre", "echantillon"
    if en_place[0] < requetes_min:
        return "attendre", "reference"
    if p95 * 100 > lenteur_max * en_place[2]:
        return "revenir", "lenteur"
    return "promouvoir", "sain"


def principal():
    try:
        decision, raison = juger(*lire(sys.stdin.read()))
    except (ValueError, KeyError, TypeError) as erreur:
        print(f"mesures invalides : {erreur}", file=sys.stderr)
        return 2
    print(json.dumps({"decision": decision, "raison": raison}))
    return CODES[decision]


if __name__ == "__main__":
    sys.exit(principal())

"""Ce qui ne dépend d'aucun framework : appeler un outil, suivre les réparations, refuser une fin sans preuve.

Tout l'état tient dans un dictionnaire JSON, « suivi ». Un framework peut donc l'enregistrer et le relire.
"""
import contextlib
import json
import os
import sys
import time
import urllib.request

OUTILS = os.environ.get("OUTILS_URL", "")
REPETITIONS, ERREURS, REFUS = 3, 3, 2
BUDGET = {"tours": 12, "jetons": 40000, "secondes": 120}
ISSUES = ("resolu", "impossible", "information")


class Arret(Exception):
    """La mission s'arrête. L'état dit pourquoi : budget, boucle, echec ou erreur."""

    def __init__(self, etat, raison):
        super().__init__(raison)
        self.etat = etat


def http(adresse, corps=None):
    donnees = None if corps is None else json.dumps(corps).encode()
    requete = urllib.request.Request(adresse, donnees, {"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=30) as r:
        return json.load(r)


def contrats():
    """Rend les contrats, sans le champ « effet », et le nom des outils qui changent le monde."""
    liste = http(f"{OUTILS}/outils")
    effets = {c["function"]["name"] for c in liste if c.pop("effet", False)}
    return liste, effets


def commencer(budget=None):
    return {"journal": [], "a_verifier": {}, "vus": {}, "changements": 0, "erreurs": 0, "refus": 0,
            "tours": 0, "jetons": 0, "debut": time.time(), "budget": BUDGET | (budget or {})}


def noter(suivi, etat, **details):
    suivi["journal"].append({"tour": suivi["tours"], "etat": etat, **details})


def avant_appel(suivi):
    """À placer juste avant chaque appel au modèle : c'est là que l'argent part."""
    b = suivi["budget"]
    if suivi["tours"] >= b["tours"]:
        raise Arret("budget", f"{suivi['tours']} tours")
    if suivi["jetons"] >= b["jetons"]:
        raise Arret("budget", f"{suivi['jetons']} jetons")
    if time.time() - suivi["debut"] >= b["secondes"]:
        raise Arret("budget", "durée dépassée")
    suivi["tours"] += 1


def executer(suivi, effets, connus, nom, arguments):
    """Exécute un outil et met le suivi à jour. Une erreur est rendue au modèle, pas levée."""
    if nom not in connus:
        resultat = {"erreur": "outil inconnu", "conseil": "Utilisez un outil de la liste.", "invalide": True}
    elif not isinstance(arguments, dict):
        arguments, resultat = {}, {"erreur": "les arguments ne sont pas du JSON", "conseil": "Envoyez un objet.", "invalide": True}
    else:
        resultat = http(f"{OUTILS}/outils/{nom}", arguments)
    reussi, service = "erreur" not in resultat, str(arguments.get("service"))
    noter(suivi, "agir", outil=nom, arguments=arguments, statut="ok" if reussi else "erreur")
    if nom in effets and "invalide" not in resultat:           # Un appel refusé n'a rien touché.
        suivi["a_verifier"][service] = reussi
        suivi["changements"] += reussi
    elif nom == "lire_etat" and reussi and resultat["resultat"]["etat"] == "en marche":
        suivi["a_verifier"].pop(service, None)
    contenu = json.dumps(resultat, ensure_ascii=False)
    cle = json.dumps([nom, arguments, contenu, 0 if nom in effets else suivi["changements"]], ensure_ascii=False)
    suivi["vus"][cle] = suivi["vus"].get(cle, 0) + 1
    if suivi["vus"][cle] == REPETITIONS:
        raise Arret("boucle", f"{nom} répété {REPETITIONS} fois, avec le même résultat")
    suivi["erreurs"] = 0 if reussi else suivi["erreurs"] + 1
    if suivi["erreurs"] == ERREURS:
        raise Arret("echec", f"{ERREURS} erreurs d'outil de suite")
    return contenu


def verifier(suivi, issue, compte_rendu):
    """Rend ce qui manque, ou une chaîne vide. Le troisième refus arrête la mission."""
    manque = ""
    if issue not in ISSUES or not compte_rendu:
        manque = "issue ou compte_rendu manquant"
    elif issue == "resolu" and suivi["a_verifier"]:
        manque = f"rien ne prouve que {', '.join(sorted(suivi['a_verifier']))} fonctionne : appelle lire_etat, puis répare ou termine avec « impossible »"
    if not manque:
        noter(suivi, "terminer", statut=issue)
        return ""
    refuser(suivi, manque)
    return manque


def refuser(suivi, raison):
    noter(suivi, "refuser", raison=raison)
    suivi["refus"] += 1
    if suivi["refus"] > REFUS:
        raise Arret("echec", "fin refusée : " + raison)


def bilan(etat, reponse, suivi):
    return {"etat": etat, "reponse": reponse, "tours": suivi["tours"], "jetons": suivi["jetons"], "journal": suivi["journal"]}


def servir(conduire):
    """Une mission par ligne. conduire(demande, suivi) rend (issue, compte rendu), ou lève Arret."""
    for ligne in sys.stdin:
        demande = json.loads(ligne)
        suivi = commencer(demande.get("budget"))
        try:
            with contextlib.redirect_stdout(sys.stderr):         # Certains frameworks bavardent sur la sortie standard.
                etat, reponse = conduire(demande, suivi)
        except Arret as arret:
            etat, reponse = arret.etat, str(arret)
        except Exception as erreur:                              # Un framework a ses propres exceptions : toutes sont une panne.
            etat, reponse = "erreur", type(erreur).__name__
            print(f"{type(erreur).__name__} : {erreur}"[:500], file=sys.stderr)
        print(json.dumps(bilan(etat, reponse, suivi), ensure_ascii=False), flush=True)

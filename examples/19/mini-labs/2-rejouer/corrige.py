"""Cent documents, trois en erreur. Voir depart.py pour l'énoncé."""
import copy


def derouler(document, etapes, journal):
    for nom, etape in etapes:
        entree = copy.deepcopy(document)                         # L'étape peut abîmer ce qu'elle reçoit. On garde l'original.
        try:
            document = etape(document)
        except Exception as erreur:
            journal.append({"id": entree["id"], "etat": "en erreur", "etape": nom, "erreur": f"{type(erreur).__name__}: {erreur}", "entree": entree})
            return False
    journal.append({"id": document["id"], "etat": "réussi", "etape": None, "erreur": None, "entree": copy.deepcopy(document)})
    return True


def passer(documents, etapes, journal):
    for document in documents:
        derouler(document, etapes, journal)


def rejouer(journal, etapes, corrections):
    derniers = {ligne["id"]: ligne for ligne in journal}         # La dernière ligne d'un document dit son état actuel.
    reussites = 0
    for ident, ligne in derniers.items():
        if ligne["etat"] == "en erreur":
            rang = [nom for nom, _ in etapes].index(ligne["etape"])
            reussites += derouler({**copy.deepcopy(ligne["entree"]), **corrections.get(ident, {})}, etapes[rang:], journal)
    return reussites

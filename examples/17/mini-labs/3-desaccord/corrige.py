"""Mini-lab 3, corrigé."""


def verifier(avis, journal):
    return avis["cause"] == "aucune" or avis["preuve"] in journal.split("\n")


def trancher(a, b, journal, arbitre):
    bons = [avis for avis in (a, b) if verifier(avis, journal)]
    if len(bons) == 2 and a["cause"] == b["cause"]:
        return a, "accord"
    prouves = [avis for avis in bons if avis["cause"] != "aucune"]
    if len(bons) == 1 and prouves:                               # Un seul des deux montre une vraie ligne : pas besoin de juge.
        return prouves[0], "preuve"
    if len(bons) == 2:
        choix = arbitre(a, b, journal)
        if verifier(choix, journal) and choix["cause"] in (a["cause"], b["cause"]):  # L'arbitre choisit, il n'invente pas une troisième cause.
            return choix, "arbitre"
    return None, "humain"

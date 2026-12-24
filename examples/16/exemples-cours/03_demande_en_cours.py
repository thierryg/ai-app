"""Un serveur pose une question, un autre reçoit la réponse. Aucun des deux ne retient rien."""
from commun import demande, dit, donnees, jeton, lancer, poster, serveur, CLE_ETAT

dossier = donnees()
un, deux = lancer(dossier), lancer(dossier)
acces, oui = jeton(droits="lire agir"), {"accord": {"action": "accept", "content": {"confirmer": True}}}


def appeler(port, id_, service="orion", **suite):
    return poster(port, demande("tools/call", id_, {"elicitation": {}}, name="redemarrer_service", arguments={"service": service}, **suite), acces)[2]


r = appeler(un, 1)["result"]
etat = r["requestState"]
print("serveur 1, appel 1  :", r["resultType"], "|", r["inputRequests"]["accord"]["params"]["message"])
print("état confié         :", len(etat), "octets | contient", sorted(serveur.ouvrir(etat, CLE_ETAT)))
print("même état, vega     :", dit(appeler(deux, 2, "vega", inputResponses=oui, requestState=etat)))
print("un caractère changé :", dit(appeler(deux, 3, inputResponses=oui, requestState=("A" if etat[0] != "A" else "B") + etat[1:])))
print("serveur 2, appel 4  :", dit(appeler(deux, 4, inputResponses=oui, requestState=etat)))
print("rejoué, serveur 1   :", dit(appeler(un, 5, inputResponses=oui, requestState=etat)))
print("actions au journal  :", len((dossier / "actions.jsonl").read_text().splitlines()))

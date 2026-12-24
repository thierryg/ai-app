"""Un jeton dit qui, quoi, jusqu'à quand, et surtout pour QUEL service."""
import http.client
import json

from commun import EMETTEUR, demande, dit, donnees, jeton, lancer, poster

port = lancer(donnees())
liste = demande("tools/list")

statut, entetes, _ = poster(port, liste)
print("sans jeton            :", statut)
print("  le refus indique    :", entetes["WWW-Authenticate"])
c = http.client.HTTPConnection("127.0.0.1", port)
c.request("GET", "/.well-known/oauth-protected-resource/mcp")
description = json.load(c.getresponse())
print("  jetons délivrés par :", description["authorization_servers"][0] == EMETTEUR and EMETTEUR, "| droits de base :", description["scopes_supported"])

for nom, acces in (("jeton d'alice, lire", jeton()), ("jeton périmé", jeton(duree=-1)), ("jeton de la facturation", jeton(aud="http://facturation.test/mcp"))):
    statut, _, r = poster(port, liste, acces)
    print(f"{nom:<22}: {statut}", [o["name"] for o in r["result"]["tools"]] if r else "")

agir = demande("tools/call", name="redemarrer_service", arguments={"service": "vega"})
statut, entetes, r = poster(port, agir, jeton())
print("alice veut agir       :", statut, "|", dit(r), "|", entetes["WWW-Authenticate"].split(", ", 1)[1])

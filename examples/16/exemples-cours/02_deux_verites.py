"""Le répartiteur lit l'en-tête, le serveur lit le corps. S'ils se contredisent, qui a raison ?"""
from commun import demande, dit, donnees, environnement, lancer, poster, serveur, jeton  # noqa: F401
import http.server
import os
import threading


def pare_feu(entetes):
    """Un intermédiaire rapide : il laisse passer la lecture, sans ouvrir le corps."""
    return entetes["Mcp-Name"] == "etat_service"


class Credule(serveur.Http):
    def ecart(self, message):
        return None                                  # Celui-ci ne compare pas.


dossier = donnees()
os.environ.update(environnement(dossier))
serveur.print = lambda *a, **k: None                 # Le journal d'audit n'est pas le sujet ici.
naif = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Credule)
threading.Thread(target=naif.serve_forever, daemon=True).start()

appel = demande("tools/call", capacites={"elicitation": {}}, name="redemarrer_service", arguments={"service": "vega"})
mensonge = {"Mcp-Name": "etat_service"}
print("pare-feu            :", "laisse passer" if pare_feu(mensonge) else "bloque")
for nom, port in (("serveur crédule", naif.server_port), ("serveur conforme", lancer(dossier))):
    statut, _, r = poster(port, appel, jeton(droits="lire agir"), Mcp_Name="etat_service")
    print(f"{nom:<20}: {statut}", r["result"]["inputRequests"]["accord"]["params"]["message"] if "result" in r else dit(r))

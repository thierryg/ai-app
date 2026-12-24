"""La correction : le même serveur, qui comprend aussi « initialize ». Les anciens clients gardent la lecture seule."""
import http.server
import json
import os
import pathlib
import sys

sys.path.insert(0, os.environ.get("SOLUTION_PYTHON", str(pathlib.Path(__file__).resolve().parent / "../solution/python3")))
import serveur  # noqa: E402

ANCIENNE = "2025-11-25"
traiter_recent = serveur.traiter


def est_ancien(message):
    """Une demande récente porte toujours sa version. Son absence désigne l'ancienne époque."""
    params = message.get("params") if isinstance(message, dict) else None
    return isinstance(message, dict) and "id" in message and serveur.P + "protocolVersion" not in ((params or {}).get("_meta") or {})


def traiter(message, qui):
    if not est_ancien(message):
        return traiter_recent(message, qui)
    print(json.dumps({"epoque": "ancienne", "methode": message.get("method"), "qui": qui["nom"]}), file=sys.stderr, flush=True)   # Compter les retardataires.
    if message.get("method") == "initialize":
        return 200, {"jsonrpc": "2.0", "id": message["id"], "result": {"protocolVersion": ANCIENNE, "capabilities": {"tools": {}, "resources": {}},
                                                                       "serverInfo": {"name": "supervision", "version": "1.0.0"}}}
    if message.get("method") == "ping":
        return 200, {"jsonrpc": "2.0", "id": message["id"], "result": {}}
    params = message.get("params") or {}
    meta = {serveur.P + "protocolVersion": serveur.VERSION, serveur.P + "clientCapabilities": {}}      # Aucune capacité supposée : pas de question à la personne.
    statut, reponse = traiter_recent(message | {"params": params | {"_meta": meta}}, qui)
    for champ in ("resultType", "ttlMs", "cacheScope"):
        reponse.get("result", {}).pop(champ, None)
    return statut, reponse


class Http(serveur.Http):
    def ecart(self, message):
        return None if est_ancien(message) else super().ecart(message)


serveur.traiter = traiter

if __name__ == "__main__":
    if sys.argv[1:2] == ["http"]:
        http.server.ThreadingHTTPServer((os.environ.get("ADRESSE", "127.0.0.1"), int(sys.argv[2])), Http).serve_forever()
    else:
        serveur.stdio()

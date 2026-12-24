"""Ce que partagent les exemples : lancer le serveur de la solution, fabriquer une demande, l'envoyer."""
import atexit
import http.client
import json
import os
import pathlib
import shutil
import socket
import subprocess
import sys
import tempfile
import time

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI / "../solution/python3"))
import serveur  # noqa: E402

P = "io.modelcontextprotocol/"
RESSOURCE, EMETTEUR = "http://supervision.test/mcp", "http://jetons.test"
CLE_JETONS, CLE_ETAT = "cle-des-jetons", "cle-des-etats"


def demande(methode, id_=1, capacites=None, version="2026-07-28", **params):
    return {"jsonrpc": "2.0", "id": id_, "method": methode, "params": params | {
        "_meta": {P + "protocolVersion": version, P + "clientCapabilities": capacites or {}}}}


def jeton(sub="alice", droits="lire", aud=RESSOURCE, duree=60):
    return serveur.signer({"iss": EMETTEUR, "aud": aud, "sub": sub, "scope": droits, "exp": time.time() + duree}, CLE_JETONS)


def donnees():
    dossier = pathlib.Path(tempfile.mkdtemp())
    atexit.register(shutil.rmtree, dossier, True)
    shutil.copytree(ICI / "../donnees", dossier, dirs_exist_ok=True)
    return dossier


def environnement(dossier):
    return os.environ | {"DONNEES": str(dossier), "SECRET_JETONS": CLE_JETONS, "SECRET_ETAT": CLE_ETAT, "RESSOURCE": RESSOURCE, "EMETTEUR": EMETTEUR}


def lancer(dossier, fichier=ICI / "../solution/python3/serveur.py"):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    p = subprocess.Popen([sys.executable, str(fichier), "http", str(port)], env=environnement(dossier), stderr=subprocess.DEVNULL)
    atexit.register(p.wait)
    atexit.register(p.kill)
    while True:
        try:
            socket.create_connection(("127.0.0.1", port), 1).close()
            return port
        except OSError:
            time.sleep(0.02)


def poster(port, message, jeton_=None, **entetes):
    """Rend (statut, en-têtes, réponse). Les en-têtes requis sont déduits du corps ; « entetes » les remplace."""
    params = message.get("params", {})
    h = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream", "MCP-Protocol-Version": "2026-07-28", "Mcp-Method": message["method"]}
    if nom := params.get("name") or params.get("uri"):
        h["Mcp-Name"] = nom
    if jeton_:
        h["Authorization"] = "Bearer " + jeton_
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    c.request("POST", "/mcp", json.dumps(message), h | {k.replace("_", "-"): v for k, v in entetes.items()})
    r = c.getresponse()
    octets = r.read()
    return r.status, r.headers, json.loads(octets) if octets else None


def dit(reponse):
    if "error" in reponse:
        return f"erreur {reponse['error']['code']} : {reponse['error']['message']}"
    return reponse["result"]["content"][0]["text"]

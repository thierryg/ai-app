"""Incrément 16 : les mêmes outils, offerts à n'importe quel hôte MCP. Lecture seule, par l'entrée standard, donc sans port ouvert.

    JOURNAUX=/var/log/demo SERVICES=web,base python3 -m assistant.mcp
"""
import json
import os
import sys

from . import outils

P, VERSION = "io.modelcontextprotocol/", "2026-07-28"
CACHE = {"ttlMs": 60_000, "cacheScope": "private"}


class ErreurRpc(Exception):
    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.contenu = {"code": code, "message": message} | ({"data": data} if data else {})


def catalogue():
    """Le contrat du chapitre 8, dans la forme de MCP : trois champs changent de nom, aucun ne change de sens."""
    fonctions = [c["function"] for c in outils.CONTRATS]
    return [{"name": f["name"], "description": f["description"], "inputSchema": f["parameters"], "annotations": {"readOnlyHint": True}}
            for f in fonctions]


def traiter(systeme, message):
    """Rend la réponse, ou None pour une notification."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0" or not isinstance(message.get("method"), str):
        return {"jsonrpc": "2.0", "error": {"code": -32600, "message": "message JSON-RPC invalide"}}
    if "id" not in message:
        return None
    try:
        reponse = {"result": {"resultType": "complete"} | repondre(systeme, message["method"], message.get("params"))}
    except ErreurRpc as erreur:
        reponse = {"error": erreur.contenu}
    return {"jsonrpc": "2.0", "id": message["id"]} | reponse


def repondre(systeme, methode, params):
    meta = params.get("_meta") if isinstance(params, dict) else None
    version = meta.get(P + "protocolVersion") if isinstance(meta, dict) else None
    if version != VERSION:
        raise ErreurRpc(-32022, f"version non prise en charge ; ce serveur parle : {VERSION}", {"supported": [VERSION], "requested": str(version)})
    if not isinstance(meta.get(P + "clientCapabilities"), dict):
        raise ErreurRpc(-32602, "clientCapabilities manque dans _meta")
    if methode == "server/discover":
        return {"supportedVersions": [VERSION], "capabilities": {"tools": {}}, "_meta": {P + "serverInfo": {"name": "assistant", "version": "16"}}} | CACHE
    if methode == "tools/list":
        return {"tools": catalogue()} | CACHE
    if methode != "tools/call":
        raise ErreurRpc(-32601, "méthode inconnue")
    if params.get("name") not in systeme.outils:
        raise ErreurRpc(-32602, "outil inconnu")
    appel = {"id": "mcp", "function": {"name": params["name"], "arguments": json.dumps(params.get("arguments", {}))}}
    contenu = json.loads(systeme.executer(appel)["content"])     # Mêmes contrôles, mêmes limites que pour notre propre modèle.
    resultat = contenu.get("erreur", contenu.get("resultat"))
    texte = resultat if isinstance(resultat, str) else json.dumps(resultat, ensure_ascii=False)
    return {"content": [{"type": "text", "text": texte}], "isError": "erreur" in contenu}


def servir(systeme, entree, sortie):
    for ligne in entree:
        try:
            reponse = traiter(systeme, json.loads(ligne))
        except ValueError:
            reponse = {"jsonrpc": "2.0", "error": {"code": -32700, "message": "ce n'est pas du JSON"}}
        if reponse:
            print(json.dumps(reponse, ensure_ascii=False), file=sortie, flush=True)


if __name__ == "__main__":
    env = os.environ
    services = [s for s in env.get("SERVICES", "").split(",") if s]
    servir(outils.OutilsSysteme(env["JOURNAUX"], services, env.get("SONDE", "systemctl is-active").split()), sys.stdin, sys.stdout)

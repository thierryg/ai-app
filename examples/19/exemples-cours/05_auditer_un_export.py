"""Relit des workflows exportés, sans les exécuter. Que se passe-t-il si un nœud qui appelle l'extérieur échoue ?

python3 05_auditer_un_export.py [fichier.json …]
"""
import json
import pathlib
import re
import sys

ATELIER = pathlib.Path(__file__).resolve().parent.parent / "workflows"
SECRET = re.compile(r"(sk-[A-Za-z0-9]{8,}|Bearer [A-Za-z0-9._-]{12,}|\"password\": ?\"[^\"{]+\")")


def n8n(export):
    flux = export[0] if isinstance(export, list) else export
    for n in flux["nodes"]:
        if n["type"].endswith(".httpRequest"):
            yield n["name"], bool(n.get("retryOnFail")), n.get("onError", "stopWorkflow") != "stopWorkflow", n["parameters"].get("url", "")


def node_red(export):
    surveilles = [set(n["scope"] or []) for n in export if n["type"] == "catch"]
    partout = any(n["type"] == "catch" and not n["scope"] for n in export)
    for n in export:
        if n["type"] == "http request":                          # Il ne lève pas d'erreur sur un code 503 : au flux de lire statusCode.
            yield n["name"], False, partout or any(n["id"] in s for s in surveilles), n["url"]


def activepieces(export):
    def suivre(etape):
        while etape:
            reglage = etape["settings"]
            if reglage.get("actionName") == "send_request":
                yield etape["displayName"], reglage["input"]["failureMode"].startswith("retry"), \
                    reglage["errorHandlingOptions"]["continueOnFailure"]["value"], reglage["input"]["url"]
            for branche in etape.get("children", []):
                yield from suivre(branche)
            etape = etape.get("nextAction")
    yield from suivre(export["trigger"])


def lire(fichier):
    texte = fichier.read_text("utf-8")
    export = json.loads(texte)
    if isinstance(export, dict) and "trigger" in export:
        genre, noeuds = "Activepieces", activepieces(export)
    elif isinstance(export, list) and "nodes" not in export[0]:
        genre, noeuds = "Node-RED", node_red(export)
    else:
        genre, noeuds = "n8n", n8n(export)
    return genre, list(noeuds), SECRET.findall(texte)


if __name__ == "__main__":
    fichiers = [pathlib.Path(a) for a in sys.argv[1:]] or [ATELIER / "n8n/documents.json", ATELIER / "node-red/flows.json", ATELIER / "activepieces/documents.json"]
    for fichier in fichiers:
        genre, noeuds, secrets = lire(fichier)
        print(f"{genre} : {len(noeuds)} appels vers l'extérieur, {len(secrets)} secret(s) en clair")
        for nom, essais, issue, url in noeuds:
            print(f"  {nom:<24} réessaie : {'oui' if essais else 'non'}   en cas d'échec : {'continue' if issue else 'ARRÊT'}   {url}")

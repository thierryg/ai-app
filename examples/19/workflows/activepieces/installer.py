"""Crée le compte local du TP, importe documents.json, le publie, et affiche l'adresse du webhook. Bibliothèque standard seulement.

python3 installer.py                  (AP_URL, AP_COMPTE et AP_MOT_DE_PASSE sont facultatifs)
"""
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

BASE = os.environ.get("AP_URL", "http://127.0.0.1:8125") + "/api/v1"
COMPTE = {"email": os.environ.get("AP_COMPTE", "formateur@exemple.invalid"), "password": os.environ.get("AP_MOT_DE_PASSE", "Motdepasse-tp-1")}
PIECES = ("http", "webhook")


def appeler(methode, chemin, corps=None, jeton=""):
    demande = urllib.request.Request(BASE + chemin, None if corps is None else json.dumps(corps).encode(),
                                     {"Content-Type": "application/json", "Authorization": f"Bearer {jeton}"}, method=methode)
    with urllib.request.urlopen(demande, timeout=60) as r:
        return json.loads(r.read() or b"null")


def patienter(quoi, essai):
    for _ in range(150):
        try:
            return essai()
        except (OSError, ValueError):
            time.sleep(2)
    sys.exit(f"{quoi} : toujours rien après cinq minutes")


def connexion():
    try:
        return appeler("POST", "/authentication/sign-in", COMPTE)
    except urllib.error.HTTPError:
        return appeler("POST", "/authentication/sign-up", {**COMPTE, "firstName": "Formateur", "lastName": "TP", "trackEvents": False, "newsLetter": False})


patienter("le serveur", lambda: appeler("GET", "/flags"))
jeton = patienter("le compte", connexion)["token"]
projet = appeler("GET", "/projects", jeton=jeton)["data"][0]["id"]
for piece in PIECES:                                             # Le catalogue se remplit après le démarrage, depuis Internet.
    patienter(f"la pièce {piece}", lambda: appeler("GET", f"/pieces/@activepieces/piece-{piece}?projectId={projet}", jeton=jeton))
flux = json.loads(pathlib.Path(__file__).with_name("documents.json").read_text("utf-8"))
connus = appeler("GET", f"/flows?projectId={projet}&limit=100", jeton=jeton)["data"]
ident = next((f["id"] for f in connus if f["version"]["displayName"] == flux["displayName"]), None) \
    or appeler("POST", "/flows", {"displayName": flux["displayName"], "projectId": projet}, jeton)["id"]
appeler("POST", f"/flows/{ident}", {"type": "IMPORT_FLOW", "request": flux}, jeton)
etat = appeler("POST", f"/flows/{ident}", {"type": "LOCK_AND_PUBLISH", "request": {}}, jeton)["status"]
print(f"flux publié ({etat}) :\n{BASE}/webhooks/{ident}/sync")

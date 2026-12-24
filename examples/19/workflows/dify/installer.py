"""Crée le compte local du TP, importe documents.yaml, le publie, et affiche la clé d'API. Bibliothèque standard seulement.

python3 installer.py                  (DIFY_URL, DIFY_COMPTE et DIFY_MOT_DE_PASSE sont facultatifs)
"""
import base64
import http.cookiejar
import json
import os
import pathlib
import sys
import urllib.error
import urllib.request

BASE = os.environ.get("DIFY_URL", "http://127.0.0.1:8127") + "/console/api"
COMPTE, MOT = os.environ.get("DIFY_COMPTE", "formateur@exemple.org"), os.environ.get("DIFY_MOT_DE_PASSE", "Motdepasse-tp-1")
cookies = http.cookiejar.CookieJar()
navigateur = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookies))


def appeler(methode, chemin, corps=None):
    entetes = {"Content-Type": "application/json"}
    entetes |= {"X-CSRF-Token": c.value for c in cookies if c.name.endswith("csrf_token")}
    demande = urllib.request.Request(BASE + chemin, None if corps is None else json.dumps(corps).encode(), entetes, method=methode)
    try:
        with navigateur.open(demande, timeout=120) as r:
            return json.loads(r.read() or b"null")
    except urllib.error.HTTPError as erreur:
        sys.exit(f"{methode} {chemin} : HTTP {erreur.code} {erreur.read().decode()[:400]}")


if appeler("GET", "/setup")["step"] == "not_started":
    appeler("POST", "/setup", {"email": COMPTE, "name": "Formateur", "password": MOT})
appeler("POST", "/login", {"email": COMPTE, "password": base64.b64encode(MOT.encode()).decode(), "remember_me": True})
connus = [a["id"] for a in appeler("GET", "/apps?page=1&limit=100&name=Documents")["data"]]
flux = {"mode": "yaml-content", "yaml_content": pathlib.Path(__file__).with_name("documents.yaml").read_text("utf-8")}
importe = appeler("POST", "/apps/imports", flux | ({"app_id": connus[0]} if connus else {}))
if importe["status"] == "pending":
    importe = appeler("POST", f"/apps/imports/{importe['id']}/confirm", {})
if not importe["status"].startswith("completed"):
    sys.exit(f"import refusé : {importe}")
ident = importe["app_id"]
appeler("POST", f"/apps/{ident}/workflows/publish", {"marked_name": "", "marked_comment": ""})
appeler("POST", f"/apps/{ident}/api-enable", {"enable_api": True})
cles = appeler("GET", f"/apps/{ident}/api-keys")["data"]
print(f"flux publié ({importe['status']}). Clé d'API :\n{(cles or [appeler('POST', f'/apps/{ident}/api-keys', {})])[0]['token']}")

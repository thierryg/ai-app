"""Démarrer, interroger, casser et réparer la plateforme de recette. Tout passe par Docker Compose, sous un nom de projet à part."""
import json
import os
import pathlib
import secrets
import subprocess
import time
import urllib.error
import urllib.request

API = f"http://127.0.0.1:{os.environ.get('PORT_API', '8171')}"


class Plateforme:
    def __init__(self, racine, version="dev"):
        self.dossier = pathlib.Path(racine) / "examples/33/workflows/recette"
        self.env = os.environ | {"VERSION": version, "MOT_DE_PASSE": os.environ.get("MOT_DE_PASSE") or secrets.token_hex(12)}

    def compose(self, *arguments, entree=None, **env):
        r = subprocess.run(["docker", "compose", *arguments], cwd=self.dossier, env=self.env | env, input=entree, capture_output=True)
        if r.returncode:
            raise RuntimeError(f"docker compose {arguments[0]} : {r.stderr.decode()[-600:]}")
        return r.stdout.decode("utf-8", "replace")

    def demarrer(self):
        self.compose("up", "-d", "--build", "--wait")

    def detruire(self):
        self.compose("down", "-v", "--remove-orphans")

    def psql(self, requete):
        return self.compose("exec", "-T", "base", "psql", "-U", "assistant", "-Atc", requete).strip()

    # ---- Une question, comme un client ----
    @staticmethod
    def demander(question, delai=30, cle=None):
        """Rend le code HTTP et la durée en millisecondes. 0 : aucune réponse, ce qui est pire que toute erreur."""
        entetes = {"Content-Type": "application/json", "Idempotency-Key": cle or "recette-" + secrets.token_hex(8)}
        debut = time.monotonic()
        try:
            with urllib.request.urlopen(urllib.request.Request(API + "/v1/questions", json.dumps({"question": question}).encode(), entetes), timeout=delai) as r:
                code = r.status
                r.read()
        except urllib.error.HTTPError as e:
            code = e.code
        except OSError:
            code = 0
        return code, round((time.monotonic() - debut) * 1000)

    # ---- Les pannes : comment les provoquer, comment les réparer ----
    PANNES = {
        "base arrêtée": (("stop", "-t", "1", "base"), ("start", "base")),
        "base gelée": (("pause", "base"), ("unpause", "base")),
        "modèle arrêté": (("stop", "-t", "1", "modele"), ("start", "modele")),
        "modèle très lent": (("up", "-d", "--wait", "--no-deps", "modele", "LATENCE=25000"), ("up", "-d", "--wait", "--no-deps", "modele")),
        "gateway arrêtée": (("stop", "-t", "1", "gateway"), ("start", "gateway")),
        "mauvaise clé": (("up", "-d", "--wait", "--no-deps", "api", "CLE=cle-perimee"), ("up", "-d", "--wait", "--no-deps", "api"))}

    def jouer(self, geste):
        env = dict(x.split("=") for x in geste if "=" in x)
        self.compose(*(x for x in geste if "=" not in x), **env)

    def casser(self, panne):
        self.jouer(self.PANNES[panne][0])

    def reparer(self, panne):
        self.jouer(self.PANNES[panne][1])

    def attendre_le_retour(self, limite=60):
        """Le temps jusqu'à la première vraie réponse. Un voyant vert ne suffit pas : on pose une question."""
        debut = time.monotonic()
        while time.monotonic() - debut < limite:
            if self.demander("Es-tu revenue ?", 5)[0] in (200, 201):
                return round((time.monotonic() - debut) * 1000)
            time.sleep(0.3)
        return limite * 1000

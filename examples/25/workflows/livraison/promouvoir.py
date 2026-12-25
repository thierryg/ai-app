"""Faire entrer une version nouvelle en production, une part du trafic après l'autre.

python3 promouvoir.py 1.1.0          Chaque étape est un commit. Le cluster, lui, n'est jamais modifié à la main.
"""
import argparse
import collections
import functools
import json
import math
import os
import pathlib
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid

RACINE = pathlib.Path(__file__).resolve().parents[4]
PAQUET = "plateforme"


def lancer(*commande, **options):
    return subprocess.run(commande, check=True, capture_output=True, text=True, **options).stdout.strip()


# ---- La décision (exemple 06 du cours)

def au_plus(k, n, p):
    return sum(math.comb(n, i) * p**i * (1 - p) ** (n - i) for i in range(k + 1))


def verdict(echecs, demandes, permis, certitude=0.95):
    if 1 - au_plus(echecs - 1, demandes, permis) < 1 - certitude:
        return "retirer"
    return "continuer" if au_plus(echecs, demandes, 3 * permis) < 1 - certitude else "attendre"


# ---- Les gestes. Le test les remplace.

class Gestes:
    def __init__(self, depot, url):
        self.depot, self.url = pathlib.Path(depot), url
        self.fichier = self.depot / PAQUET / "versions.json"

    def controler(self):
        """Dans l'image de test, qui contient Helm et sa version exacte."""
        r = subprocess.run([sys.executable, "scripts/conteneur.py", "langages", "python3", "examples/25/workflows/livraison/controler.py",
                            "fil-rouge/deploiement/plateforme", "fil-rouge/deploiement/plateforme/versions.json"], cwd=RACINE, check=False)
        return r.returncode == 0

    def lire(self):
        return json.loads(self.fichier.read_text())

    def pousser(self, versions, message):
        self.fichier.write_text(json.dumps(versions, indent=2, ensure_ascii=False) + "\n")
        git = ("git", "-C", str(self.depot), "-c", "user.name=livraison", "-c", "user.email=livraison@exemple.invalid")
        lancer(*git, "commit", "-qam", message)
        return lancer(*git, "rev-parse", "HEAD")

    def attendre(self, commit, limite=180):
        """Synchronisé sur CE commit, et sain. « Sain » tout court parlerait peut-être de la version d'avant."""
        argo = ("kubectl", "-n", "argocd")
        lancer(*argo, "annotate", "application", PAQUET, "argocd.argoproj.io/refresh=normal", "--overwrite")
        fin = time.monotonic() + limite
        while time.monotonic() < fin:
            etat = json.loads(lancer(*argo, "get", "application", PAQUET, "-o", "json")).get("status", {})
            sync = etat.get("sync", {})
            if sync.get("revision") == commit and sync.get("status") == "Synced":
                sante = etat.get("health", {}).get("status")
                if sante == "Healthy":
                    return True
                if sante == "Degraded":
                    return False
            time.sleep(1)
        return False

    def demander(self):
        """Rend (version, réussite). La version vient de la réponse elle-même."""
        requete = urllib.request.Request(f"{self.url}/v1/questions", b'{"question": "Tout va bien ?"}', {"Idempotency-Key": uuid.uuid4().hex})
        try:
            with urllib.request.urlopen(requete, timeout=10) as r:
                return r.headers["X-Version"], True
        except urllib.error.HTTPError as e:
            return e.headers["X-Version"], e.code < 500          # Une question refusée n'est pas une panne.
        except OSError:
            return None, False


# ---- Le workflow

def observer(gestes, version, permis, maximum, dire):
    """Compter les échecs de la version à l'essai, jusqu'à en être sûr. Les deux voies voient les mêmes minutes."""
    compte = collections.defaultdict(lambda: [0, 0])             # version -> [échecs, demandes]
    for _ in range(maximum):
        servie, reussie = gestes.demander()
        compte[servie][0] += not reussie
        compte[servie][1] += 1
        echecs, demandes = compte[version]
        if demandes and demandes % 20 == 0 and servie == version and (v := verdict(echecs, demandes, permis)) != "attendre":
            break
    else:
        v = "attendre"
    for nom, (echecs, demandes) in sorted(compte.items(), key=str):
        dire(f"   {nom} : {echecs} échec(s) sur {demandes}")
    return v


def promouvoir(gestes, version, permis=0.01, maximum=3000, dire=functools.partial(print, flush=True)):
    avant = gestes.lire()
    if avant["api"]["version"] == version or avant["essai"]["actif"]:
        dire("rien à faire : version déjà servie, ou essai déjà en cours")
        return False
    dire("1. contrôler le paquet")
    if not gestes.controler():
        dire("   refusé : rien n'a été envoyé")
        return False
    dire(f"2. essayer {version} à côté de {avant['api']['version']}")
    saine = gestes.attendre(gestes.pousser({**avant, "essai": {"actif": True, "version": version}}, f"Essai de {version}"))
    dire(f"3. observer{'' if saine else ' : impossible, elle ne démarre pas'}")
    v = observer(gestes, version, permis, maximum, dire) if saine else "retirer"
    if v == "continuer":
        dire(f"4. promouvoir {version}")
        if gestes.attendre(gestes.pousser({"api": {**avant["api"], "version": version}, "essai": {"actif": False, "version": ""}}, f"Promotion de {version}")):
            return True
        dire("   la montée échoue : retour arrière")
    else:
        dire(f"4. retirer {version}" + (" : pas de preuve, donc pas de promotion" if v == "attendre" else ""))
    dire("   état d'avant rétabli" if gestes.attendre(gestes.pousser(avant, f"Retrait de {version}")) else "   ATTENTION : l'état d'avant n'est pas rétabli, appelez quelqu'un")
    return False


if __name__ == "__main__":
    o = argparse.ArgumentParser()
    o.add_argument("version")
    o.add_argument("--url", default=f"http://127.0.0.1:{os.environ.get('PORT_WEB', '8152')}")
    o.add_argument("--depot", default=os.environ.get("DEPOT", str(pathlib.Path.home() / ".cache/cursus-gitops/plateforme")))
    c = o.parse_args()
    sys.exit(not promouvoir(Gestes(c.depot, c.url), c.version))

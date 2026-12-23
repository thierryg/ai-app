#!/usr/bin/env python3
"""Vérifie que le poste est prêt pour les ateliers.

    python3 diagnostic.py            rapport lisible
    python3 diagnostic.py --json     rapport exploitable par un script

Code de sortie : 0 si tout l'indispensable est présent, 1 sinon. Bibliothèque standard uniquement.
"""
import argparse
import dataclasses
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import urllib.request

OK, AVERTISSEMENT, ECHEC = "ok", "avertissement", "échec"


@dataclasses.dataclass
class Resultat:
    nom: str
    etat: str
    detail: str
    remede: str = ""


def executer(*commande):
    """Renvoie (code, sortie). Une commande absente ou bloquée devient un résultat, pas une exception."""
    try:
        retour = subprocess.run(commande, capture_output=True, text=True, timeout=10)
        return retour.returncode, (retour.stdout + retour.stderr).strip()
    except FileNotFoundError:
        return 127, "commande introuvable"
    except subprocess.TimeoutExpired:
        return 124, "aucune réponse en 10 s"


def comparer(texte, minimum):
    """Extrait la première version d'un texte et la compare, nombre par nombre."""
    trouve = re.search(r"\d+(?:\.\d+)+", texte)
    if not trouve:
        return None, False
    version = tuple(int(n) for n in trouve[0].split("."))
    return trouve[0], version >= minimum


def outil(nom, commande, minimum, remede):
    code, sortie = executer(*commande)
    if code:
        return Resultat(nom, ECHEC, sortie.splitlines()[0] if sortie else f"code {code}", remede)
    version, suffisante = comparer(sortie, minimum)
    attendu = ".".join(map(str, minimum))
    if not suffisante:
        return Resultat(nom, ECHEC, f"version {version or 'illisible'}, minimum {attendu}", remede)
    return Resultat(nom, OK, f"version {version}")


def demon_docker():
    code, sortie = executer("docker", "info", "--format", "{{.ServerVersion}}")
    if code == 0:
        return Resultat("démon Docker", OK, f"joignable, version {sortie}")
    if "permission denied" in sortie.lower():
        return Resultat("démon Docker", ECHEC, "accès refusé au socket",
                        "ajoutez votre compte au groupe docker, puis reconnectez-vous")
    return Resultat("démon Docker", ECHEC, "injoignable", "sudo systemctl start docker")


def disque(chemin="/", minimum=20):
    libre = shutil.disk_usage(chemin).free / 2**30
    etat = OK if libre >= minimum else ECHEC
    return Resultat("espace disque", etat, f"{libre:.0f} Gio libres sur {chemin}",
                    "" if etat == OK else f"libérez au moins {minimum} Gio (docker system df)")


def port_libre(port):
    with socket.socket() as prise:
        prise.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            prise.bind(("127.0.0.1", port))
            return Resultat(f"port {port}", OK, "libre")
        except OSError:
            return Resultat(f"port {port}", ECHEC, "déjà utilisé", f"trouvez l'occupant : ss -ltnp 'sport = :{port}'")


def secrets(env):
    cle = env.get("LLM_API_KEY", "")
    if not cle:
        return Resultat("clé d'API", AVERTISSEMENT, "LLM_API_KEY absente",
                        "nécessaire seulement pour les modèles distants")
    return Resultat("clé d'API", OK, f"présente, {len(cle)} caractères")  # Jamais la valeur.


def modele(env):
    base = env.get("LLM_BASE_URL")
    if not base:
        return Resultat("modèle", ECHEC, "LLM_BASE_URL absente", "copiez .env.example en .env, puis chargez-le")
    requete = urllib.request.Request(base.rstrip("/") + "/models")
    if env.get("LLM_API_KEY"):
        requete.add_header("Authorization", "Bearer " + env["LLM_API_KEY"])
    try:
        with urllib.request.urlopen(requete, timeout=5) as reponse:
            noms = [m["id"] for m in json.load(reponse)["data"]]
    except (OSError, ValueError, KeyError, TypeError) as erreur:
        return Resultat("modèle", ECHEC, f"{base} : {erreur}", "démarrez le service, puis vérifiez l'adresse et le port")
    if not noms:
        return Resultat("modèle", AVERTISSEMENT, "service joignable, aucun modèle", "ollama pull qwen3.5:2b")
    return Resultat("modèle", OK, f"{len(noms)} disponible(s), dont {noms[0]}")


def gpu():
    code, sortie = executer("nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader")
    if code:
        return Resultat("GPU", AVERTISSEMENT, "aucun GPU NVIDIA détecté", "les ateliers fonctionnent aussi sur CPU")
    return Resultat("GPU", OK, sortie.splitlines()[0])


def controles(env, ports):
    yield outil("Git", ["git", "--version"], (2, 30), "sudo apt install git")
    yield outil("Python", [sys.executable, "--version"], (3, 11), "uv python install 3.13")
    yield outil("Docker", ["docker", "--version"], (24, 0), "https://docs.docker.com/engine/install/")
    yield outil("Docker Compose", ["docker", "compose", "version"], (2, 20), "sudo apt install docker-compose-plugin")
    yield demon_docker()
    yield disque()
    for port in ports:
        yield port_libre(port)
    yield secrets(env)
    yield modele(env)
    yield gpu()


def principal():
    analyseur = argparse.ArgumentParser(description="Vérifie le poste de travail")
    analyseur.add_argument("--json", action="store_true")
    analyseur.add_argument("--port", type=int, action="append", default=[], help="port qui doit être libre")
    options = analyseur.parse_args()
    resultats = list(controles(os.environ, options.port))
    if options.json:
        print(json.dumps([dataclasses.asdict(r) for r in resultats], ensure_ascii=False, indent=2))
    else:
        for r in resultats:
            print(f"[{r.etat:^13}] {r.nom:<15} {r.detail}")
            if r.remede and r.etat != OK:
                print(f"{'':16}→ {r.remede}")
    sys.exit(1 if any(r.etat == ECHEC for r in resultats) else 0)


if __name__ == "__main__":
    principal()

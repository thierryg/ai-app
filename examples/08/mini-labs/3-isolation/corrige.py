"""Exécuter un programme non fiable dans un conteneur sans réseau, sans droits et sans temps illimité.

    python3 corrige.py 'print(6 * 7)'
"""
import subprocess
import sys

IMAGE = "cursus-ia/langages:1"


def commande(nom, image=IMAGE):
    return ["docker", "run", "--rm", "--interactive", "--name", nom,
            "--network", "none",                              # Ni Internet, ni les machines voisines.
            "--read-only", "--tmpfs", "/tmp:size=16m,noexec",  # Rien à modifier, un petit brouillon.
            "--user", "65534:65534", "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--memory", "128m", "--memory-swap", "128m", "--cpus", "0.5", "--pids-limit", "32",
            image, "python3", "-I", "-"]                      # Le programme arrive par l'entrée standard.


def executer(programme, nom, delai=10, taille=2000):
    try:
        r = subprocess.run(commande(nom), input=programme, text=True, capture_output=True, timeout=delai)
    except subprocess.TimeoutExpired:
        # Arrêter le client « docker » ne suffit pas : le conteneur, lui, continuerait.
        subprocess.run(["docker", "kill", nom], capture_output=True)
        return {"erreur": "délai dépassé"}
    return {"code": r.returncode, "sortie": r.stdout[-taille:], "erreurs": r.stderr[-taille:]}


if __name__ == "__main__":
    print(executer(sys.argv[1], "cursus-bac-a-sable"))

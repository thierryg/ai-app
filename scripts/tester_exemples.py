#!/usr/bin/env python3
"""Compile et teste les solutions des ateliers dans l'image des langages.

    python3 scripts/tester_exemples.py [--chapitre 00] [--langage python3]

Convention : chaque dossier examples/NN/solution/<langage>/ contient un Makefile avec les
cibles « construire » et « executer ». Les tests de examples/NN/tests/ s'appliquent à tous
les langages. Un faux serveur LLM est fourni par la variable LLM_BASE_URL.
"""
import argparse
import concurrent.futures
import os
import pathlib
import subprocess
import sys
import threading

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import conteneur  # noqa: E402

RACINE = conteneur.RACINE
LANGAGES = ("c", "cpp23", "golang", "python3", "rust", "nodejs", "java")


def tester(dossier):
    sys.path.insert(0, str(RACINE / "outils/faux-llm"))
    from faux_llm import Serveur
    serveur = Serveur(("127.0.0.1", 0))
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    environnement = {**os.environ, "SOLUTION": str(dossier),
                     "LLM_BASE_URL": f"http://127.0.0.1:{serveur.server_port}/v1"}
    try:
        for commande, cwd in ((["make", "-s", "construire"], dossier),
                              ([sys.executable, "-m", "unittest", "discover", "-s", str(dossier.parents[1] / "tests")],
                               RACINE)):
            retour = subprocess.run(commande, cwd=cwd, env=environnement, capture_output=True, text=True, timeout=300)
            if retour.returncode:
                return retour.stdout + retour.stderr
        return None
    except subprocess.TimeoutExpired as erreur:
        return f"délai dépassé : {erreur.cmd}"
    finally:
        serveur.shutdown()


def principal():
    analyseur = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    analyseur.add_argument("--chapitre", default="*")
    analyseur.add_argument("--langage", choices=LANGAGES)
    options = analyseur.parse_args()
    if not conteneur.dans_conteneur("langages"):
        sys.exit(conteneur.executer("langages", ["python3", "scripts/tester_exemples.py", *sys.argv[1:]]))
    dossiers = [d for d in sorted(RACINE.glob(f"examples/{options.chapitre}/solution/*/"))
                if d.is_dir() and (not options.langage or d.name == options.langage)]
    if not dossiers:
        sys.exit("Aucune solution trouvée.")
    echecs = 0
    with concurrent.futures.ThreadPoolExecutor(4) as executeur:
        for dossier, erreur in zip(dossiers, executeur.map(tester, dossiers)):
            print(f"{'ÉCHEC ' if erreur else 'réussi'}  {dossier.relative_to(RACINE)}")
            if erreur:
                echecs += 1
                print("    " + erreur.strip().replace("\n", "\n    "))
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    principal()

#!/usr/bin/env python3
"""Compile et teste les solutions des ateliers dans l'image des langages.

    python3 scripts/tester_exemples.py [--chapitre 00] [--langage python3]

Convention : chaque dossier examples/NN/solution/<langage>/ contient un Makefile avec les
cibles « construire » et « executer ». Les tests de examples/NN/tests/ s'appliquent à tous
les langages. Tout autre dossier contenant un fichier test_*.py (exemples du cours, outils,
workflows) est testé aussi. Un dossier marqué « .image-ia » l'est dans l'image « ia ». Un faux serveur LLM est fourni par la variable LLM_BASE_URL.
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
    if dossier.name in LANGAGES and dossier.parent.name == "solution":
        commandes = [(["make", "-s", "construire"], dossier),
                     ([sys.executable, "-m", "unittest", "discover", "-s", str(dossier.parents[1] / "tests")], RACINE)]
    else:  # Exemples du cours, outils et workflows : ils portent leurs propres tests.
        commandes = [([sys.executable, "-m", "unittest", "discover", "-s", str(dossier)], RACINE)]
    try:
        for commande, cwd in commandes:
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
    dans_ia = conteneur.dans_conteneur("ia")
    if not dans_ia and not conteneur.dans_conteneur("langages"):
        commande = ["python3", "scripts/tester_exemples.py", *sys.argv[1:]]
        code = conteneur.executer("langages", commande)
        if not options.langage and any(RACINE.glob(f"examples/{options.chapitre}/**/.image-ia")):
            code = conteneur.executer("ia", commande) or code
        sys.exit(code)
    dossiers = [d for d in sorted(RACINE.glob(f"examples/{options.chapitre}/solution/*/"))
                if d.name in LANGAGES and (not options.langage or d.name == options.langage)]
    if not options.langage:
        dossiers += sorted({f.parent for f in RACINE.glob(f"examples/{options.chapitre}/**/test_*.py")
                            if f.parent.name != "tests"})
        if options.chapitre == "*":  # Le fil rouge n'appartient à aucun chapitre en particulier.
            dossiers += sorted({f.parent for f in RACINE.glob("fil-rouge/**/test_*.py")})
        dossiers = [d for d in dossiers if not (d / ".echec-volontaire").exists()]
    # Un dossier marqué « .image-ia » a besoin de PyTorch et du modèle réel : il n'est testé que dans cette image.
    dossiers = [d for d in dossiers if (d / ".image-ia").exists() == dans_ia]
    if not dossiers:
        sys.exit("Aucune solution trouvée.")
    echecs = 0
    with concurrent.futures.ThreadPoolExecutor(2 if dans_ia else 6) as executeur:
        for dossier, erreur in zip(dossiers, executeur.map(tester, dossiers)):
            print(f"{'ÉCHEC ' if erreur else 'réussi'}  {dossier.relative_to(RACINE)}", flush=True)
            if erreur:
                echecs += 1
                print("    " + erreur.strip().replace("\n", "\n    "))
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    principal()

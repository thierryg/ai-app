#!/usr/bin/env python3
"""Compile et teste les solutions des ateliers dans l'image des langages.

    python3 scripts/tester_exemples.py [--chapitre 00] [--langage python3]

Convention : chaque dossier examples/NN/solution/<langage>/ contient un Makefile avec les
cibles « construire » et « executer ». Les tests de examples/NN/tests/ s'appliquent à tous
les langages. Tout autre dossier contenant un fichier test_*.py (exemples du cours, outils,
workflows) est testé aussi. Un dossier marqué « .image-ia », « .image-agents », « .image-durable », « .image-mlops », « .image-adaptation », « .image-navigateur » ou « .image-voix » l'est dans cette image. Un faux serveur LLM est fourni par la variable LLM_BASE_URL.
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
FRAMEWORKS = ("langgraph", "pydantic_ai", "crewai")               # Chapitre 14 : trois solutions en Python.
PARTICULIERES = ("ia", "agents", "durable", "mlops", "adaptation", "navigateur", "voix")                            # Images demandées par un fichier « .image-NOM ».


def tester(dossier):
    sys.path.insert(0, str(RACINE / "outils/faux-llm"))
    from faux_llm import Serveur
    serveur = Serveur(("127.0.0.1", 0))
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    environnement = {**os.environ, "SOLUTION": str(dossier),
                     "LLM_BASE_URL": f"http://127.0.0.1:{serveur.server_port}/v1"}
    if dossier.name in (*LANGAGES, *FRAMEWORKS) and dossier.parent.name == "solution":
        commandes = [(["make", "-s", "construire"], dossier),
                     ([sys.executable, "-m", "unittest", "discover", "-s", str(dossier.parents[1] / "tests")], RACINE)]
    else:  # Exemples du cours, outils et workflows : ils portent leurs propres tests.
        marques = [m for m in (dossier / ".image-agents", dossier / ".image-durable") if m.exists()]
        nom = marques[0].read_text(encoding="utf-8").strip() if marques else ""     # Son contenu, facultatif, nomme l'environnement.
        python = f"/venv/{nom}/bin/python" if nom else sys.executable
        commandes = [([python, "-m", "unittest", "discover", "-s", str(dossier)], RACINE)]
    try:
        for commande, cwd in commandes:
            retour = subprocess.run(commande, cwd=cwd, env=environnement, capture_output=True, text=True, timeout=600)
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
    analyseur.add_argument("--langage", choices=(*LANGAGES, *FRAMEWORKS))
    options = analyseur.parse_args()
    ici = next((nom for nom in PARTICULIERES if conteneur.dans_conteneur(nom)), None)
    if not ici and not conteneur.dans_conteneur("langages"):
        commande = ["python3", "scripts/tester_exemples.py", *sys.argv[1:]]
        if options.langage in LANGAGES:  # L'image de chaque solution demandée, et aucune autre.
            demandes = RACINE.glob(f"examples/{options.chapitre}/solution/{options.langage}")
            images = sorted({next((nom for nom in PARTICULIERES if (d / f".image-{nom}").exists()), "langages") for d in demandes})
        else:
            images = [] if options.langage else ["langages"]
            images += [nom for nom in PARTICULIERES if any(RACINE.glob(f"examples/{options.chapitre}/**/.image-{nom}"))]
        if not images:
            sys.exit("Aucune solution trouvée.")
        codes = [conteneur.executer(image, commande) for image in images]
        sys.exit(max(codes))
    dossiers = [d for d in sorted(RACINE.glob(f"examples/{options.chapitre}/solution/*/"))
                if d.name in (*LANGAGES, *FRAMEWORKS) and (not options.langage or d.name == options.langage)]
    if not options.langage:
        dossiers += sorted({f.parent for f in RACINE.glob(f"examples/{options.chapitre}/**/test_*.py")
                            if f.parent.name != "tests"})
        if options.chapitre == "*":  # Le fil rouge n'appartient à aucun chapitre en particulier.
            dossiers += sorted({f.parent for f in RACINE.glob("fil-rouge/**/test_*.py")})
        dossiers = [d for d in dossiers if not any((p / ".echec-volontaire").exists() for p in (d, *d.parents[:3]))]
    # Un dossier marqué « .image-ia » a besoin de PyTorch : il n'est testé que dans cette image. De même pour « agents ».
    dossiers = [d for d in dossiers if next((nom for nom in PARTICULIERES if (d / f".image-{nom}").exists()), None) == ici]
    if not dossiers:
        sys.exit("Aucune solution trouvée.")
    echecs = 0
    with concurrent.futures.ThreadPoolExecutor(2 if ici == "ia" else 6) as executeur:
        for dossier, erreur in zip(dossiers, executeur.map(tester, dossiers)):
            print(f"{'ÉCHEC ' if erreur else 'réussi'}  {dossier.relative_to(RACINE)}", flush=True)
            if erreur:
                echecs += 1
                print("    " + erreur.strip().replace("\n", "\n    "))
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    principal()

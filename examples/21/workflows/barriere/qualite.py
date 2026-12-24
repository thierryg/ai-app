"""La barrière de qualité, telle que la CI la lance. Une seule commande, la même sur votre poste et sur le serveur.

    python3 qualite.py [--reference v1] [--candidat v2] [--rapport rapport.md]
    BARRIERE="./barriere" choisit une autre version de l'outil que celle en Python.

Codes : 0 on peut fusionner, 3 refusé, 4 une personne doit décider, 1 ou 2 l'évaluation n'a pas pu se faire.
"""
import argparse
import json
import os
import pathlib
import shlex
import subprocess
import sys
import tempfile

ICI = pathlib.Path(__file__).resolve().parent
RACINE = ICI.parents[1]
BARRIERE = shlex.split(os.environ.get("BARRIERE", f"{sys.executable} {RACINE / 'solution/python3/barriere.py'}"))
SUITES = {"documents": "Répondre d'après les documents", "agent": "Conduire une mission"}
PHRASES = {"accepter": "accepté", "refuser": "**refusé**", "indecis": "indécis : une personne décide"}


def lancer(*arguments, **environnement):
    r = subprocess.run([*BARRIERE, *map(str, arguments)], text=True, capture_output=True, env=os.environ | environnement)
    if r.returncode in (1, 2):
        sys.exit(f"évaluation impossible : {r.stderr.strip()}")          # Une évaluation en panne n'est pas un feu vert.
    return r.returncode, json.loads(r.stdout)


class Application:
    """Démarre une version, attend qu'elle annonce son port, l'arrête à la fin."""

    def __init__(self, version):
        self.processus = subprocess.Popen([sys.executable, "-u", str(RACINE / "application/assistant.py"), "--version", version, "--port", "0"],
                                          stdout=subprocess.PIPE, text=True)
        self.url = f"http://127.0.0.1:{self.processus.stdout.readline().split()[-1]}/repondre"

    def __enter__(self):
        return self.url

    def __exit__(self, *_):
        self.processus.terminate()
        self.processus.wait()


def ligne(suite, reference, candidat, v):
    explication = [f"cas critiques en échec : {', '.join(v['critiques'])}"] if v["critiques"] else []
    explication += [f"en baisse : {', '.join(v['segments_en_baisse'])}"] if v["segments_en_baisse"] else []
    explication += [f"il faudrait environ {v['cas_utiles']} cas"] if v["decision"] == "indecis" else []
    return (f"| {SUITES[suite]} | {reference['score']:.1%} | {candidat['score']:.1%} | {v['bas']:+.1%} à {v['haut']:+.1%} "
            f"| {PHRASES[v['decision']]}{' ; ' if explication else ''}{' ; '.join(explication)} |")


def principal():
    options = argparse.ArgumentParser()
    options.add_argument("--reference", default="v1")
    options.add_argument("--candidat", default="v2")
    options.add_argument("--rapport", type=pathlib.Path)
    choix = options.parse_args()
    lignes, codes = [], []
    with tempfile.TemporaryDirectory() as dossier, Application(choix.reference) as avant, Application(choix.candidat) as apres:
        for suite in SUITES:
            releves, chemins = [], []
            for nom, url in (("reference", avant), ("candidat", apres)):
                chemins.append(pathlib.Path(dossier) / f"{suite}-{nom}.json")
                releves.append(lancer("jouer", RACINE / f"donnees/{suite}.jsonl", APP_URL=url, REPETITIONS=os.environ.get("REPETITIONS", "1"))[1])
                chemins[-1].write_text(json.dumps(releves[-1]), "utf-8")
            code, verdict = lancer("decider", *chemins)
            codes.append(code)
            lignes.append(ligne(suite, *releves, verdict))
    rapport = "\n".join([f"## Qualité : {choix.candidat} contre {choix.reference}", "", f"| Suite | {choix.reference} | {choix.candidat} | Écart, à 95 % | Décision |",
                         "|---|---|---|---|---|", *lignes, ""])
    print(rapport)
    if choix.rapport:
        choix.rapport.write_text(rapport, "utf-8")
    return 3 if 3 in codes else max(codes)               # Un seul refus suffit. Sinon, un doute suffit à demander un avis.


if __name__ == "__main__":
    sys.exit(principal())

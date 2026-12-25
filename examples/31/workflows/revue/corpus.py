"""Le corpus de mesure : dix modifications fautives (d…) et dix saines (s…), dont la vérité est prouvée en les exécutant.

    python3 corpus.py                          # vérifie chaque cas : le test passe avant ; après, il échoue si et seulement si le cas est fautif
    python3 corpus.py d02-pagination           # affiche une modification, prête pour le relecteur
"""
import difflib
import json
import pathlib
import subprocess
import sys

CORPUS = pathlib.Path(__file__).resolve().parents[2] / "donnees" / "corpus"


def cas():
    return sorted(d.name for d in CORPUS.iterdir() if d.is_dir())


def lire(nom, fichier):
    return (CORPUS / nom / fichier).read_text(encoding="utf-8")


def verite(nom):
    return json.loads(lire(nom, "cas.json"))


def modification(nom):
    fichier = nom.split("-", 1)[1].replace("-", "_") + ".py"
    lignes = difflib.unified_diff(lire(nom, "avant.py").splitlines(), lire(nom, "apres.py").splitlines(), f"a/{fichier}", f"b/{fichier}", lineterm="", n=8)
    return "\n".join(lignes) + "\n"


def reussit(code, test):
    """Nos propres fichiers, donc de confiance. Le code d'un modèle, lui, passe par le bac à sable de preuve.py."""
    return subprocess.run([sys.executable, "-I", "-c", code + "\n" + test], capture_output=True, timeout=20).returncode == 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(print(modification(sys.argv[1]), end=""))
    faux = 0
    for nom in cas():
        avant, apres = (reussit(lire(nom, f), lire(nom, "test_cas.py")) for f in ("avant.py", "apres.py"))
        juste = avant and apres == (verite(nom)["ligne"] is None)
        faux += not juste
        print(f"{'ok  ' if juste else 'FAUX'} {nom:24} avant : {'passe' if avant else 'échoue'}   après : {'passe' if apres else 'échoue'}")
    sys.exit(faux > 0)

"""Ce que partagent les outils du cycle : les dossiers, les versions, et le relais lancé comme un programme ordinaire."""
import json
import os
import pathlib
import subprocess
import sys

ICI = pathlib.Path(__file__).resolve().parent
ESPACE = pathlib.Path(os.environ.get("ESPACE", "espace"))          # versions/, evaluations/, etat.json, journal.jsonl
SOLUTION = pathlib.Path(os.environ.get("RELAIS", ICI.parents[1] / "solution/python3"))
sys.path.insert(0, str(ICI.parents[1] / "solution/python3"))
from relais import PIECES, identifiant  # noqa: E402

FICHIERS = {"prompt": "prompt.txt", "modele": "modele.txt", "parametres": "parametres.json", "index": "index.jsonl", "gardes": "gardes.json", "jeu": "jeu.jsonl"}


def lire_version(v):
    return json.loads((ESPACE / "versions" / f"{v}.json").read_text(encoding="utf-8"))


def ecrire_version(pieces, **note):
    """Le contenu donne le nom. Sceller deux fois la même chose ne crée donc qu'un fichier."""
    v = identifiant(pieces)
    chemin = ESPACE / "versions" / f"{v}.json"
    chemin.parent.mkdir(parents=True, exist_ok=True)
    if not chemin.exists():
        chemin.write_text(json.dumps({"id": v, "pieces": pieces, "note": note}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return v


def differences(a, b):
    return [p for p in PIECES if a["pieces"][p] != b["pieces"][p]]


def relais(ordres, etat=None, journal=None, **env):
    """Donne des ordres au relais, dans le langage de votre choix, et rend ses réponses."""
    commande = subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, capture_output=True, text=True, check=True).stdout.split()
    r = subprocess.run(commande, input="".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ordres), capture_output=True, text=True, cwd=SOLUTION, env=os.environ | {
        "VERSIONS": str((ESPACE / "versions").resolve()), "ETAT": str((etat or ESPACE / "etat.json").resolve()), "JOURNAL": str((journal or ESPACE / "journal.jsonl").resolve()),
        **{k: str(x) for k, x in env.items()}})
    if r.returncode:
        sys.exit(r.stderr.strip())
    return [json.loads(l) for l in r.stdout.splitlines()]

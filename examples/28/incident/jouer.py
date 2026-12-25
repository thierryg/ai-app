"""Rejoue deux jours de l'assistant : vendredi, puis lundi. Sans réseau, avec le fournisseur simulé.

    python3 jouer.py             ce que l'équipe a vu
    python3 jouer.py --corrige   le même lundi, avec le travail de nuit prudent
"""
import hashlib
import json
import os
import pathlib
import sys
import tempfile
import threading

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parent / "workflows/cycle")]
os.environ["ESPACE"] = tempfile.mkdtemp()
import commun  # noqa: E402
import fournisseur  # noqa: E402
from reindexer import reindexer, reindexer_prudent  # noqa: E402

FRAGMENTS = [json.loads(l) for l in (ICI.parents[1] / "12/donnees/structure.jsonl").read_text(encoding="utf-8").splitlines()]
EQUIPES = ["achats", "développement", "exploitation", "ressources humaines", "réseau", "support"]
VENDREDI = {"equipes": EQUIPES}
LUNDI = {"equipes": ["production" if e == "exploitation" else e for e in EQUIPES]}    # Dimanche, l'annuaire a renommé une équipe.
court = lambda t: hashlib.sha256(t.encode()).hexdigest()[:8]


def journee(nom, index):
    """Les questions du jeu. Rend la réponse donnée à chacune."""
    app = commun.ICI / "application"
    pieces = {p: (app / f).read_text(encoding="utf-8").strip() for p, f in commun.FICHIERS.items()}
    pieces["index"] = "".join(json.dumps(i, ensure_ascii=False) + "\n" for i in index)
    v = commun.ecrire_version(pieces)
    etat, journal = commun.ESPACE / f"{nom}.json", commun.ESPACE / f"{nom}.jsonl"
    etat.write_text(json.dumps({"stable": v, "canari": None, "part": 0}))
    questions = [json.loads(l)["question"] for l in pieces["jeu"].splitlines()]
    commun.relais([{"question": q, "utilisateur": "x"} for q in questions], etat, journal)
    traces = [json.loads(l) for l in journal.read_text(encoding="utf-8").splitlines()]
    sans = sum(t["brut"] == "ABSENT" for t in traces)
    print(f"{nom:9} déploiements 0   erreurs 0   prompt {court(pieces['prompt'])}   modèle {traces[0]['modele']}   jetons {sum(t['jetons'] for t in traces) // len(traces)}   sans réponse {sans} sur {len(traces)}")
    return {t["question"]: t["brut"] for t in traces}


def main():
    s = fournisseur.creer()
    threading.Thread(target=s.serve_forever, daemon=True).start()
    os.environ["LLM_BASE_URL"] = f"http://127.0.0.1:{s.server_port}/v1"
    hier = reindexer(FRAGMENTS, VENDREDI)
    avant = journee("vendredi", hier)
    print()
    try:
        lundi = reindexer_prudent(FRAGMENTS, LUNDI, hier) if "--corrige" in sys.argv else reindexer(FRAGMENTS, LUNDI)
    except ValueError as e:
        print(e)
        lundi = hier
    apres = journee("lundi", lundi)
    autres = [q for q in avant if avant[q] != apres[q]]
    print(f"{len(autres)} réponses ont changé depuis vendredi")
    for q in autres[:6]:
        print(f"   {q}\n      vendredi : {avant[q]}\n      lundi    : {apres[q]}")
    s.shutdown()
    s.server_close()


if __name__ == "__main__":
    main()

"""Mesure les étapes du RAG sur les 54 questions jugées : recherche, justesse, confiance, durée.

python3 etapes.py [étapes] [--detail]     exemple : etapes.py 0,1,5 --detail
Variables : LLM_BASE_URL, LLM_MODEL, RECHERCHE_URL, JETON. PROGRAMME change la solution mesurée, QUESTIONS le jeu,
RELEVE garde chaque réponse dans un fichier.
"""
import concurrent.futures
import json
import os
import pathlib
import re
import shlex
import statistics
import subprocess
import sys
import time

ICI = pathlib.Path(__file__).parent
sys.path.insert(0, str(ICI.parent / "donnees"))
from preparer import normaliser  # noqa: E402

PROGRAMME = shlex.split(os.environ.get("PROGRAMME", f"{sys.executable} {ICI.parent}/solution/python3/rag.py"))
QUESTIONS = [json.loads(ligne) for ligne in open(ICI.parent / "donnees" / os.environ.get("QUESTIONS", "questions.jsonl"), encoding="utf-8")]
TEXTES = {f["id"]: normaliser(f["texte"]) for nom in ("naif", "structure")
          for f in map(json.loads, open(ICI.parent / f"donnees/{nom}.jsonl", encoding="utf-8"))}


def juger(question, sortie):
    lus = [TEXTES[i] for i in sortie.get("passages", [])]
    trouvees = [any(normaliser(p) in t for t in lus) for p in question["preuves"]]
    texte = sortie.get("reponse", "").casefold().replace("\u202f", " ").replace("\u00a0", " ")
    points = [bool(re.search(a, texte)) for a in question["attendus"]]
    absente = question["genre"] == "absente"
    return {"recherche": all(trouvees), "juste": sortie["statut"] == "absent" if absente else bool(points) and all(points),
            "points": sum(points)}


def passer(etape, questions):
    """Un processus par file : deux questions avancent ensemble, comme deux personnes."""
    with subprocess.Popen(PROGRAMME, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) as p:
        for q in questions:
            debut = time.perf_counter()
            demande = {c: q[c] for c in ("question", "historique") if c in q} | {"etape": etape}
            p.stdin.write(json.dumps(demande) + "\n")
            p.stdin.flush()
            sortie = json.loads(p.stdout.readline())
            yield q, sortie, juger(q, sortie), time.perf_counter() - debut
        p.stdin.close()


def mesurer(etape):
    with concurrent.futures.ThreadPoolExecutor(2) as files:
        return [r for lot in files.map(lambda d: list(passer(etape, QUESTIONS[d::2])), range(2)) for r in lot]


if __name__ == "__main__":
    etapes = [int(e) for e in sys.argv[1].split(",")] if len(sys.argv) > 1 and sys.argv[1][0].isdigit() else range(6)
    genres = ["simple", "plusieurs", "suite", "synthèse", "absente"]
    print(f"{'étape':>5} {'recherche':>10} " + " ".join(f"{g:>10}" for g in genres)
          + f" {'complètes':>10} {'dont vraies':>12} {'partielles':>11} {'erreurs':>8} {'médiane':>8}")
    for etape in etapes:
        releve = mesurer(etape)
        cherchables = [j["recherche"] for q, _, j, _ in releve if q["genre"] in genres[:3]]
        lots = [[j["juste"] for q, _, j, _ in releve if q["genre"] == genre] for genre in genres]
        completes = [j["juste"] for _, s, j, _ in releve if s["statut"] == "complet"]
        print(f"{etape:>5} {sum(cherchables):>7}/{len(cherchables)} " + " ".join(f"{f'{sum(l)}/{len(l)}':>10}" for l in lots)
              + f" {len(completes):>10} {sum(completes):>12} {sum(s['statut'] == 'partiel' for _, s, _, _ in releve):>11}"
              f" {sum(s['statut'] == 'erreur' for _, s, _, _ in releve):>8} {statistics.median(d for *_, d in releve):>6.1f} s", flush=True)
        if "RELEVE" in os.environ:
            with open(os.environ["RELEVE"], "a", encoding="utf-8") as f:
                for q, s, j, duree in releve:
                    f.write(json.dumps({"etape": etape, "question": q["question"], **s, **j, "secondes": round(duree, 1)}, ensure_ascii=False) + "\n")
        if "--detail" in sys.argv:
            for q, s, j, _ in releve:
                if not j["juste"]:
                    print(f"      {q['genre']:<9} {'trouvé' if j['recherche'] else 'PAS TROUVÉ':<10} {q['question']}\n"
                          f"        → {s['statut']} : {s.get('reponse', s.get('erreur'))[:230]} {s.get('recherches', [])}", flush=True)

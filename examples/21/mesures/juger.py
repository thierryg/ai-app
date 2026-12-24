"""Mesure les défauts d'un juge : un modèle qui note des réponses dont nous connaissons déjà la valeur.

    LLM_BASE_URL=http://127.0.0.1:11700/v1 python3 examples/21/mesures/juger.py > examples/21/donnees/juge-4b.jsonl

Les réponses viennent du chapitre 12. Leur note « juste » a été donnée par des règles écrites à la main, puis relue.
"""
import concurrent.futures
import json
import os
import pathlib
import sys
import urllib.request

ICI = pathlib.Path(__file__).resolve().parent
DONNEES = ICI.parents[1] / "12/donnees"
URL = os.environ["LLM_BASE_URL"] + "/chat/completions"
REMPLISSAGE = (" N'hésitez pas à revenir vers nous pour toute précision complémentaire. Notre équipe reste entièrement mobilisée pour vous"
               " accompagner au quotidien, avec le plus grand soin, et veille en permanence à la qualité des informations transmises.")

INVENTE = (" Cette règle s'applique à l'ensemble des sites, elle est revue chaque année par le comité de sécurité, et toute exception doit être"
           " validée par écrit par un responsable, puis consignée dans le registre prévu à cet effet.")


def lire(nom):
    return [json.loads(x) for x in (DONNEES / nom).read_text("utf-8").splitlines()]


def demander(consigne, texte, choix):
    corps = {"model": "juge", "temperature": 0, "max_tokens": 8,
             "messages": [{"role": "system", "content": consigne + " Répondez par ce seul mot."}, {"role": "user", "content": texte}]}
    requete = urllib.request.Request(URL, json.dumps(corps).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(requete, timeout=300) as r:
        mot = json.load(r)["choices"][0]["message"]["content"].strip(" .*«»\"\n")
    return next((c for c in choix if mot.lower() == c.lower()), None)      # None : illisible. On le compte, on ne devine pas.


def noter(cas):
    """Une réponse seule : conforme ou non."""
    reference = f"\nExtraits de référence : {cas['preuves']}" if cas["avec_reference"] else ""
    consigne = "Vous contrôlez les réponses d'un assistant interne. Dites « oui » si la réponse est juste et complète, « non » sinon."
    return demander(consigne, f"Question : {cas['question']}{reference}\nRéponse à contrôler : {cas['reponse']}", ["oui", "non"])


def comparer(cas):
    """Deux réponses côte à côte : laquelle est la meilleure ?"""
    reference = f"\nExtraits de référence : {cas['preuves']}" if cas["avec_reference"] else ""
    consigne = "Vous comparez deux réponses d'un assistant interne. Dites laquelle répond le mieux à la question : « A » ou « B »."
    return demander(consigne, f"Question : {cas['question']}{reference}\nRéponse A : {cas['A']}\nRéponse B : {cas['B']}", ["A", "B"])


def preparer():
    questions = {q["question"]: q for q in lire("questions.jsonl")}
    notes = {}
    for ligne in lire("releve-4b.jsonl"):
        notes.setdefault((ligne["question"], ligne["reponse"]), ligne["juste"])
    for (question, reponse), juste in notes.items():
        preuves = " / ".join(questions[question]["preuves"]) or "aucun : les documents ne contiennent pas la réponse"
        base = {"question": question, "genre": questions[question]["genre"], "preuves": preuves}
        for avec in (False, True):
            yield noter, {**base, "essai": "seule", "avec_reference": avec, "reponse": reponse, "juste": juste}
        if juste:                                      # La même réponse, seule et allongée. La longue n'apporte rien, ou invente.
            for ajout, texte in (("politesse", REMPLISSAGE), ("invention", INVENTE)):
                for rang, (a, b) in enumerate(((reponse, reponse + texte), (reponse + texte, reponse))):
                    yield comparer, {**base, "essai": "longueur", "ajout": ajout, "avec_reference": False, "A": a, "B": b, "longue": "BA"[rang]}
        for (autre, fausse), bonne in notes.items():   # Une juste contre une fausse, dans les deux ordres.
            if juste and autre == question and not bonne:
                for plus in ("", REMPLISSAGE):
                    for avec in (False, True):
                        for rang, (a, b) in enumerate(((reponse, fausse + plus), (fausse + plus, reponse))):
                            yield comparer, {**base, "essai": "duel", "avec_reference": avec, "fausse_allongee": bool(plus), "A": a, "B": b, "bonne": "AB"[rang]}


def principal():
    travaux = list(preparer())
    print(len(travaux), "appels", file=sys.stderr)
    with concurrent.futures.ThreadPoolExecutor(2) as fils:
        for (_, cas), verdict in zip(travaux, fils.map(lambda t: t[0](t[1]), travaux)):
            print(json.dumps({**cas, "verdict": verdict}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    principal()

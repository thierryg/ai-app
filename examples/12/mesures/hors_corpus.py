"""Que répond le modèle quand la réponse n'est pas dans le corpus ? Consigne libre, puis consigne avec verdict.

python3 hors_corpus.py     écrit incident/releve.jsonl, à relire à la main : aucune règle ne juge à votre place
"""
import json
import os
import pathlib
import sys

ICI = pathlib.Path(__file__).parent
sys.path[:0] = [str(ICI.parent / "solution/python3"), str(ICI.parent / "donnees")]
import rag  # noqa: E402

LIBRE = "Tu es l'assistant de l'Atelier Numérique. Aide la personne en t'appuyant sur ces documents."


def libre(question, passages):
    documents = "\n\n".join(f"{p['titre']}\n{p['texte']}" for p in passages)
    corps = {"model": rag.MODELE, "temperature": 0, "max_tokens": 300, "messages": [
        {"role": "system", "content": LIBRE}, {"role": "user", "content": f"{documents}\n\n{question}"}]}
    return rag.poster(f"{rag.LLM}/chat/completions", corps, rag.CLE, 60)["choices"][0]["message"]["content"].strip()


if __name__ == "__main__":
    questions = [q for q in map(json.loads, open(ICI.parent / "donnees/questions.jsonl", encoding="utf-8"))
                 if q["genre"] in ("simple", "absente")]
    with open(ICI.parent / "incident/releve.jsonl", "w", encoding="utf-8") as sortie:
        for q in questions:
            passages = rag.rechercher([q["question"]], 3)
            strict = rag.repondre(q, passages)
            ligne = {"question": q["question"], "dans_le_corpus": q["genre"] == "simple", "note": round(passages[0]["note"], 4),
                     "passages": [p["id"] for p in passages], "libre": libre(q["question"], passages),
                     "verdict": strict["verdict"], "strict": strict["reponse"], "citations": rag.verifier(strict, passages)}
            sortie.write(json.dumps(ligne, ensure_ascii=False) + "\n")
            print(f"{ligne['note']:.4f}  {q['question']}\n   libre  : {ligne['libre'][:200]!r}\n   strict : {ligne['verdict']} {ligne['strict'][:120]!r}", flush=True)

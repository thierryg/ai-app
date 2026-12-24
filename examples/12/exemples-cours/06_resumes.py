"""RAPTOR en miniature : chercher dans les phrases ET dans les résumés. Les résumés viennent du modèle local."""
import collections
import json
import math
import re

from commun import DONNEES, lire

VIDES = set("le la les un une des de du d l à a au aux et est sont que qui quel quelle on se ce ces en pour par sur dans il elle".split())


def mots(texte):
    return [m[:6] for m in re.findall(r"\w+", texte.casefold()) if m not in VIDES]     # Six lettres : « sauvegarde(s) » se rejoignent.


def bm25(etageres, question, k1=1.2, b=0.75):
    sacs = {nom: collections.Counter(mots(texte)) for nom, texte in etageres.items()}
    moyenne = sum(map(sum, (s.values() for s in sacs.values()))) / len(sacs)

    def note(sac):
        total = 0
        for m in set(mots(question)):
            presents = sum(m in s for s in sacs.values())
            idf = math.log(1 + (len(sacs) - presents + 0.5) / (presents + 0.5))
            total += idf * sac[m] * (k1 + 1) / (sac[m] + k1 * (1 - b + b * sum(sac.values()) / moyenne))
        return total
    return sorted(((round(note(s), 1), nom) for nom, s in sacs.items()), reverse=True)[:3]


if __name__ == "__main__":
    resumes = json.loads((DONNEES / "resumes.json").read_text(encoding="utf-8"))
    feuilles = {f["id"]: f["titre"] + " " + f["texte"] for f in lire("structure.jsonl") if f["equipe"] != "achats"}
    etages = feuilles | {f"RÉSUMÉ {nom}": texte for nom, texte in resumes["documents"].items()} | {"RÉSUMÉ GÉNÉRAL": resumes["general"]}
    print(f"{len(feuilles)} feuilles, {len(resumes['documents'])} résumés, 1 racine\n\nRacine : {resumes['general']}\n")
    for question in ("Quel est le montant de la prime ?", "De quoi parlent les règles de sauvegarde ?", "Que contient cette documentation interne ?"):
        print(question)
        for note, nom in bm25(etages, question):
            print(f"   {note:>5}  {nom}")

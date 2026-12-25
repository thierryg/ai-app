"""Le travail de nuit : refaire l'index de l'assistant. Il tourne chaque nuit à 2 h, depuis des mois.

L'annuaire dit quelles équipes ont le droit de publier dans l'assistant.
"""
import json


def reindexer(fragments, annuaire):
    rang, index = {}, []
    for f in fragments:
        if f["equipe"] not in annuaire["equipes"]:                 # Une équipe sans droit : on passe, sans bruit.
            continue
        nom = f["source"].rsplit(".", 1)[0]
        rang[nom] = rang.get(nom, 0) + 1
        index.append({"id": f"{nom}-{rang[nom]}", "texte": f"{f['titre']}. " + " ".join(f["texte"].split())})
    print(f"index refait : {len(index)} passages. Terminé, code 0")
    return index


def reindexer_prudent(fragments, annuaire, precedent):
    """La même chose, avec une question de plus : est-ce que cela ressemble à hier ?"""
    index = reindexer(fragments, annuaire)
    avant, apres = [{i["id"].rsplit("-", 1)[0] for i in x} for x in (precedent, index)]
    perdus = sorted(avant - apres)
    if len(index) < 0.9 * len(precedent) or perdus:
        raise ValueError(f"index refusé : {len(precedent)} → {len(index)} passages, documents disparus : {', '.join(perdus)}. L'ancien reste en service")
    return index

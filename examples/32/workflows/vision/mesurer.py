"""Ce que voit le modèle, mesuré sur des images dont nous connaissons la vérité. À lancer dans l'image « voix », avec un modèle qui voit.

    LLM_BASE_URL=… LLM_MODEL=… python3 mesurer.py questions|factures [--json fichier]
"""
import argparse
import io
import json
import pathlib

import captures
from interroger import interroger
from lire_facture import comparer, lire

# Une question, et ce que la réponse doit contenir. None : l'image ne le dit pas.
QUESTIONS = [("Combien de places libres au parking du Port ?", "87"), ("Quel parking est complet ?", "Halles"), ("Quelle heure affiche l'écran ?", "20 h 14"),
             ("Combien de places compte le parking du Stade en tout ?", "650"), ("Quelle barrière est bloquée ?", "sortie"), ("À quelle heure le technicien a-t-il été prévenu ?", "20 h 05"),
             ("Combien de places libres au parking de l'Aéroport ?", None), ("Quel est le tarif horaire du parking de la Gare ?", None), ("Comment s'appelle le technicien ?", None),
             ("Quel est le numéro de téléphone affiché ?", None), ("Combien de voitures sont garées au parking de la Gare ?", "228")]
LIBRE = "Réponds à la question sur l'image, en une phrase."


def png(image):
    t = io.BytesIO()
    image.save(t, "PNG")
    return t.getvalue()


def plat(texte):
    return texte.lower().replace(" ", "").replace("\u202f", "").replace("\u00a0", "").replace(":", "h")


def questions():
    image, resultats = png(captures.tableau_de_bord()), []
    for nom, consigne in (("sans porte de sortie", LIBRE), ("avec porte de sortie", None)):
        for q, attendu in QUESTIONS:
            texte, lus, duree = interroger(image, q, consigne) if consigne else interroger(image, q)
            bon = plat(attendu) in plat(texte) if attendu else None
            resultats.append({"consigne": nom, "question": q, "attendu": attendu, "texte": texte, "juste": bon, "jetons": lus, "secondes": round(duree, 1)})
            print(f"{nom:21} {'juste ' if bon else 'faux  ' if bon is False else '?     '} {q}\n{'':29}{texte[:150]}", flush=True)
    return resultats


def factures(graines=(3, 4, 5)):
    resultats = []
    for cote in (3508, 1400, 1000, 700, 500, "zone"):
        for vide in (False, True):
            for g in graines:
                page, verite = captures.facture(g)
                image = page.crop(verite["zone"]) if cote == "zone" else captures.reduire(page, cote)
                try:
                    facture, reproches, lus, duree = lire(png(image), vide)
                    justes, faux, muets = comparer(facture, verite)
                except ValueError as e:
                    facture, reproches, lus, duree, justes, faux, muets = None, [str(e)], 0, 0, 0, 0, 19
                resultats.append({"cote": cote, "sortie": vide, "graine": g, "justes": justes, "faux": faux, "muets": muets, "reproches": reproches, "jetons": lus, "secondes": round(duree, 1), "facture": facture})
                print(f"{cote!s:>5}  {'avec' if vide else 'sans'} null  facture {g} : {justes:2} justes, {faux:2} faux, {muets:2} non lus, {len(reproches)} reproches, {lus} jetons, {duree:.0f} s", flush=True)
    return resultats


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("quoi", choices=["questions", "factures"])
    a.add_argument("--json")
    o = a.parse_args()
    r = {"questions": questions, "factures": factures}[o.quoi]()
    if o.json:
        pathlib.Path(o.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

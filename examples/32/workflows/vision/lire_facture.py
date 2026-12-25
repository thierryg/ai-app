"""Lire une facture sans croire le modèle : un schéma, le droit de dire « illisible », et l'arithmétique pour juge.

    LLM_BASE_URL=… LLM_MODEL=… python3 lire_facture.py facture.png
"""
import json
import pathlib
import sys

from interroger import interroger

SANS_SORTIE = "Recopie les lignes et le total de cette facture."
AVEC_SORTIE = "Recopie les lignes et le total de cette facture. Un nombre que tu ne lis pas nettement vaut null. Ne devine jamais : null est une bonne réponse."


def schema(vide):
    n = {"type": ["number", "null"]} if vide else {"type": "number"}
    ligne = {"type": "object", "properties": {"article": {"type": "string"}, "quantite": n, "prix": n, "montant": n}, "required": ["article", "quantite", "prix", "montant"], "additionalProperties": False}
    return {"type": "object", "properties": {"lignes": {"type": "array", "items": ligne, "maxItems": 20}, "total": n}, "required": ["lignes", "total"], "additionalProperties": False}


def verifier(facture):
    """Ce que l'arithmétique reproche à la lecture. Une facture vraie se vérifie elle-même."""
    reproches = []
    for i, l in enumerate(facture["lignes"], 1):
        if None in (l["quantite"], l["prix"], l["montant"]):
            reproches.append(f"ligne {i} : un nombre illisible")
        elif abs(round(l["quantite"] * l["prix"], 2) - l["montant"]) > 0.011:
            reproches.append(f"ligne {i} : {l['quantite']} x {l['prix']} ne font pas {l['montant']}")
    somme = sum(l["montant"] or 0 for l in facture["lignes"])
    if facture["total"] is None:
        reproches.append("total illisible")
    elif abs(somme - facture["total"]) > 0.011:
        reproches.append(f"la somme des lignes fait {somme:.2f}, pas {facture['total']}")
    return reproches


def lire(image, vide=True):
    texte, lus, duree = interroger(image, AVEC_SORTIE if vide else SANS_SORTIE, "Tu recopies des documents.", schema(vide), 1200)
    facture = json.loads(texte)
    return facture, verifier(facture), lus, duree


def comparer(facture, verite):
    """Compte les nombres justes, faux et non lus."""
    justes = faux = muets = 0
    for i, v in enumerate(verite["lignes"]):
        lu = facture["lignes"][i] if i < len(facture["lignes"]) else {}
        for champ in ("quantite", "prix", "montant"):
            x = lu.get(champ)
            justes, faux, muets = justes + (x == v[champ]), faux + (x is not None and x != v[champ]), muets + (x is None)
    x = facture["total"]
    return justes + (x == verite["total"]), faux + (x is not None and x != verite["total"]), muets + (x is None)


if __name__ == "__main__":
    facture, reproches, lus, duree = lire(pathlib.Path(sys.argv[1]).read_bytes())
    for l in facture["lignes"]:
        print(f"{l['article']:30} {l['quantite']!s:>6} {l['prix']!s:>9} {l['montant']!s:>10}")
    print(f"{'Total':30} {'':6} {'':9} {facture['total']!s:>10}\n({lus} jetons lus, {duree:.1f} s)")
    print("À vérifier par une personne : " + " ; ".join(reproches) if reproches else "Les comptes sont justes.")

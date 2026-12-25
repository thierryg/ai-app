"""Corrigé : l'arithmétique juge les nombres, le catalogue juge les mots."""
import difflib


def reproches(facture, catalogue):
    r = []
    for i, l in enumerate(facture["lignes"], 1):
        if None in (l["quantite"], l["prix"], l["montant"]):
            r.append(f"ligne {i} : un nombre illisible")
        elif abs(l["quantite"] * l["prix"] - l["montant"]) > 0.011:                # Un centime d'écart : l'arrondi.
            r.append(f"ligne {i} : {l['quantite']} x {l['prix']} font {l['quantite'] * l['prix']:.2f}, pas {l['montant']}")
        if l["article"] not in catalogue:
            proche = difflib.get_close_matches(l["article"], catalogue, 1, 0.6)
            r.append(f"ligne {i} : « {l['article']} » n'est pas au catalogue" + (f" ; peut-être « {proche[0]} » ?" if proche else ""))
    montants = [l["montant"] for l in facture["lignes"]]
    if facture["total"] is None:
        r.append("total illisible")
    elif None not in montants and abs(sum(montants) - facture["total"]) > 0.011:   # Un montant manque ? On ne peut rien dire du total.
        r.append(f"la somme des lignes fait {sum(montants):.2f}, pas {facture['total']}")
    return r

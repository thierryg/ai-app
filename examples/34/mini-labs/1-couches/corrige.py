"""Corrigé : les couches se cumulent, et l'absence des trois faits désigne l'infrastructure."""

REGLES = {"produit_du_texte": "fournisseur", "sert_a_construire": "plateforme", "agit_seul": "agent"}


def classer(faits):
    return {couche for fait, couche in REGLES.items() if faits[fait]} or {"infrastructure"}

"""Classer un produit à partir de faits observables, jamais à partir de son nom.

Un produit est décrit par trois faits :
  produit_du_texte   il calcule lui-même les réponses d'un modèle entraîné par l'éditeur ;
  sert_a_construire  il fournit de quoi écrire ou dessiner ses propres agents ;
  agit_seul          livré prêt à l'emploi, il enchaîne des actions vers un but.
"""


def classer(faits):
    """Renvoie l'ensemble des couches : « fournisseur », « plateforme », « agent », « infrastructure »."""
    # Version de départ : une seule couche par produit, ce qui est faux pour beaucoup d'entre eux.
    if faits["produit_du_texte"]:
        return {"fournisseur"}
    return {"agent"}

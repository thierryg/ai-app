"""Résumer un historique, et vérifier que rien d'essentiel n'a disparu.

`modele(texte)` reçoit une demande et rend un résumé. Il peut oublier un détail.
"""
import re

GARDES = 4                                                       # Les derniers messages restent entiers.


def essentiels(messages):
    """Ce qu'un résumé n'a pas le droit de perdre : les nombres, et les mots écrits entre « guillemets »."""
    # TODO 1 : rendre un ensemble de textes. Exemple : {"4812", "atlas"}
    return set()


def compacter(messages, modele):
    """Rend (resume, derniers). Au plus deux appels au modèle."""
    anciens, derniers = messages[:-GARDES], messages[-GARDES:]
    if not anciens:
        return "", derniers
    resume = modele("Résume cette conversation :\n" + "\n".join(anciens))
    # TODO 2 : chercher les essentiels absents du résumé. S'il en manque, redemander UNE fois, en les citant.
    # TODO 3 : s'il en manque encore, les ajouter vous-même, à la fin : « À retenir : 4812, atlas. »
    return resume, derniers

"""Traduire une panne en message que le modèle sait exploiter, sans rien révéler de la machine."""
import difflib
import json


class ValeurInconnue(Exception):
    def __init__(self, nom, recu, permis):
        super().__init__(nom)
        self.nom, self.recu, self.permis = nom, str(recu), sorted(permis)


def rediger(erreur):
    """Trois questions : que s'est-il passé, que faire maintenant, faut-il réessayer ?"""
    if isinstance(erreur, ValeurInconnue):
        proches = difflib.get_close_matches(erreur.recu, erreur.permis, 3, 0.4) or erreur.permis[:10]
        message = (f"{erreur.nom} : valeur inconnue", "Valeurs possibles : " + ", ".join(proches), True)
    elif isinstance(erreur, TimeoutError):
        message = ("l'outil n'a pas répondu à temps", "N'insistez pas. Dites que l'information manque.", False)
    elif isinstance(erreur, PermissionError):
        message = ("accès refusé", "Ne contournez pas ce refus. Signalez-le à la personne.", False)
    else:                                          # Le détail va dans nos journaux, jamais vers le modèle.
        message = ("panne interne de l'outil", "Continuez sans cette information.", False)
    return json.dumps(dict(zip(("erreur", "conseil", "reessayer"), message)), ensure_ascii=False)

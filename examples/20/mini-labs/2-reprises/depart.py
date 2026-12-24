"""Réessayer, mais pas tout, ni sans fin. À vous."""
from dataclasses import dataclass


class Definitive(Exception):
    """Recommencer ne servirait à rien."""


class Epuise(Exception):
    """On a renoncé. __cause__ porte la dernière erreur."""


@dataclass
class Politique:
    premiere: float = 1.0      # attente avant le deuxième essai, en secondes
    facteur: float = 2.0
    plafond: float = 100.0     # aucune attente ne le dépasse
    essais: int = 0            # 0 : sans limite
    delai_total: float = 0     # 0 : sans limite ; sinon, aucun essai ne COMMENCE après ce délai


def executer(activite, politique, dormir, horloge, hasard=lambda: 1.0):
    """Rend le résultat de activite(numero_essai).

    Une erreur Definitive traverse telle quelle. Les autres sont réessayées.
    Attente réelle = attente calculée × hasard(), hasard() étant entre 0,5 et 1.
    Si l'attente mène au-delà du délai total, on renonce tout de suite, sans dormir pour rien.
    """
    raise NotImplementedError

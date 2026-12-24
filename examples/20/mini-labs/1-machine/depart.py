"""Une machine à états persistante. À vous."""
TRANSITIONS = {
    ("brouillon", "soumettre"): "à valider",
    ("à valider", "accepter"): "réservé",
    ("à valider", "refuser"): "refusé",
    ("à valider", "corriger"): "brouillon",
}


class Interdit(Exception):
    pass


class Dossiers:
    def __init__(self, chemin):
        """Ouvre, ou crée, une base SQLite. Deux guichets peuvent ouvrir le même fichier."""
        raise NotImplementedError

    def etat(self, ident):
        """Un dossier jamais vu est un « brouillon »."""
        raise NotImplementedError

    def avancer(self, ident, evenement, par, depuis=None):
        """Applique l'événement et rend le nouvel état. Lève Interdit si la transition n'existe pas.

        depuis : l'état que la personne voyait à l'écran. S'il a changé entre-temps, lève Interdit.
        """
        raise NotImplementedError

    def histoire(self, ident):
        """[(evenement, nouvel état, par), …] dans l'ordre."""
        raise NotImplementedError

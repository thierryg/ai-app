"""À vous : le modèle reçoit une trace illisible, et votre arborescence avec."""
import json


class ValeurInconnue(Exception):
    def __init__(self, nom, recu, permis):
        super().__init__(nom)
        self.nom, self.recu, self.permis = nom, str(recu), sorted(permis)


def rediger(erreur):
    return json.dumps({"erreur": repr(erreur)})

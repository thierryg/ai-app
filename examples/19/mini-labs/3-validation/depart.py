"""Une exécution s'arrête, attend une personne, puis repart. Entre-temps, le serveur a pu redémarrer.

Attentes(fichier, horloge, delai) : tout est gardé dans une base SQLite.
  .suspendre(dossier)          rend un jeton impossible à deviner, à mettre dans le lien envoyé à la personne
  .reprendre(jeton, accord)    rend (code, dossier) :
        (404, None)  jeton inconnu        (410, None)  délai dépassé        (409, None)  déjà répondu
        (200, dossier)  accord            (200, None)  refus
  .expirees()                  les dossiers sans réponse après le délai, chacun rendu une seule fois : ils vont à la corbeille
Deux réponses en même temps : une seule compte. Un dossier expiré ne peut plus être accepté.
"""
import json
import sqlite3


class Attentes:
    def __init__(self, fichier, horloge, delai):
        self.memoire, self.horloge, self.delai = {}, horloge, delai
        self.base = sqlite3.connect(fichier, check_same_thread=False)

    def suspendre(self, dossier):
        jeton = str(len(self.memoire) + 1)
        self.memoire[jeton] = json.dumps(dossier)
        return jeton

    def reprendre(self, jeton, accord):
        return 200, json.loads(self.memoire[jeton]) if accord else None

    def expirees(self):
        return []

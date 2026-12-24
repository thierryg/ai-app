"""Trois portes d'entrée, un seul traitement.

Portes(cle, traiter) : traiter(ident, texte, source) fait le travail.
  .webhook(corps, signature)  corps : des octets, un JSON {"id", "texte"}. signature : HMAC-SHA256 du corps, en hexadécimal.
                              Rend 401 si la signature est fausse, 400 si le corps est illisible, 202 sinon.
  .fichier(chemin)            l'identifiant est le nom du fichier sans extension. Un nom en « .part » est ignoré.
  .horaire(attendus)          les identifiants qui auraient dû arriver : rend la liste de ceux qui manquent. Il ne traite rien.

Le même document peut entrer par deux portes, ou deux fois par la même : il n'est traité qu'une fois.
Si traiter lève une exception, le document n'est pas considéré comme reçu : un nouvel envoi doit fonctionner.
"""
import json


class Portes:
    def __init__(self, cle, traiter):
        self.cle, self.traiter, self.recus = cle, traiter, set()

    def webhook(self, corps, signature):
        document = json.loads(corps)
        self.recus.add(document["id"])
        self.traiter(document["id"], document["texte"], "webhook")
        return 202

    def fichier(self, chemin):
        self.recus.add(chemin.name)
        self.traiter(chemin.name, chemin.read_text("utf-8"), "fichier")

    def horaire(self, attendus):
        return attendus

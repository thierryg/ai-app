"""Trois portes d'entrée, un seul traitement. Voir depart.py pour l'énoncé."""
import hashlib
import hmac
import json
import threading


class Portes:
    def __init__(self, cle, traiter):
        self.cle, self.traiter, self.recus, self.verrou = cle, traiter, set(), threading.Lock()

    def entrer(self, ident, texte, source):
        with self.verrou:                                        # Regarder et réserver, d'un seul geste.
            if ident in self.recus:
                return
            self.recus.add(ident)
        try:
            self.traiter(ident, texte, source)
        except Exception:
            with self.verrou:
                self.recus.discard(ident)                        # Rien n'a été fait : le prochain envoi doit pouvoir passer.
            raise

    def webhook(self, corps, signature):
        attendue = hmac.new(self.cle, corps, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(attendue.encode(), signature.encode()):   # On vérifie les octets reçus, avant de les lire.
            return 401
        try:
            document = json.loads(corps)
            ident, texte = document["id"], document["texte"]
        except (ValueError, KeyError, TypeError):
            return 400
        if not isinstance(ident, str) or not isinstance(texte, str):
            return 400
        self.entrer(ident, texte, "webhook")
        return 202

    def fichier(self, chemin):
        if chemin.suffix != ".part":
            self.entrer(chemin.stem, chemin.read_text("utf-8"), "fichier")

    def horaire(self, attendus):
        with self.verrou:
            return [i for i in attendus if i not in self.recus]

"""Les détails techniques : modèle par HTTP, stockage en mémoire ou dans PostgreSQL."""
import http.client
import json
import threading
import urllib.request

from .domaine import Echange, ModeleIndisponible


class ModeleHttp:
    def __init__(self, base, modele, cle=None, effort=None, delai=30):
        self.base, self.modele, self.cle, self.effort, self.delai = base, modele, cle, effort, delai

    def completer(self, question):
        entetes = {"Content-Type": "application/json"}
        if self.cle:
            entetes["Authorization"] = f"Bearer {self.cle}"
        corps = {"model": self.modele, "messages": [{"role": "user", "content": question}]}
        if self.effort:
            corps["reasoning_effort"] = self.effort
        requete = urllib.request.Request(self.base + "/chat/completions", json.dumps(corps).encode(), entetes)
        try:
            with urllib.request.urlopen(requete, timeout=self.delai) as reponse:
                texte = json.load(reponse)["choices"][0]["message"]["content"]
        except (OSError, http.client.HTTPException, ValueError, KeyError, IndexError, TypeError) as erreur:
            raise ModeleIndisponible(f"le modèle n'a pas répondu correctement ({type(erreur).__name__})") from erreur
        if not texte:
            raise ModeleIndisponible("le modèle a renvoyé un texte vide")
        return texte


class DepotMemoire:
    def __init__(self):
        self.echanges, self.verrou = {}, threading.Lock()

    def reserver(self, cle, question):
        with self.verrou:
            if cle in self.echanges:
                return self.echanges[cle]
            self.echanges[cle] = Echange(cle, question)

    def terminer(self, cle, reponse):
        with self.verrou:
            self.echanges[cle] = Echange(cle, self.echanges[cle].question, reponse)

    def liberer(self, cle):
        with self.verrou:
            self.echanges.pop(cle, None)

    def lire(self, cle):
        with self.verrou:
            return self.echanges.get(cle)


class DepotPostgres:
    def __init__(self, adresse):
        from psycopg_pool import ConnectionPool  # Importé ici : le mode mémoire n'en a pas besoin.
        self.reserve = ConnectionPool(adresse, min_size=1, max_size=5, timeout=5, open=True)
        with self.reserve.connection() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS echange (
                cle text PRIMARY KEY, question text NOT NULL, reponse text,
                cree_le timestamptz NOT NULL DEFAULT now())""")

    def reserver(self, cle, question):
        with self.reserve.connection() as c:
            # La clé primaire tranche entre deux demandes simultanées, même venues de deux serveurs.
            if c.execute("INSERT INTO echange (cle, question) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                         (cle, question)).rowcount:
                return None
        return self.lire(cle)

    def terminer(self, cle, reponse):
        with self.reserve.connection() as c:
            c.execute("UPDATE echange SET reponse = %s WHERE cle = %s", (reponse, cle))

    def liberer(self, cle):
        with self.reserve.connection() as c:
            c.execute("DELETE FROM echange WHERE cle = %s AND reponse IS NULL", (cle,))

    def lire(self, cle):
        with self.reserve.connection() as c:
            ligne = c.execute("SELECT cle, question, reponse FROM echange WHERE cle = %s", (cle,)).fetchone()
        return Echange(*ligne) if ligne else None

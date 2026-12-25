"""Les détails techniques : modèle par HTTP, stockage en mémoire ou dans PostgreSQL."""
import contextlib
import http.client
import json
import os
import socket
import threading
import time
import urllib.request

from .domaine import Echange, ModeleIndisponible, StockageIndisponible


class ModeleHttp:
    def __init__(self, base, modele, cle=None, effort=None, delai=30):
        self.base, self.modele, self.cle, self.effort, self.delai = base, modele, cle, effort, delai

    def _requete(self, messages, **options):
        entetes = {"Content-Type": "application/json"}
        if isinstance(messages, str):
            messages = [{"role": "user", "content": messages}]
        if self.cle:
            entetes["Authorization"] = f"Bearer {self.cle}"
        corps = {"model": self.modele, "messages": messages, **options}
        if self.effort:
            corps["reasoning_effort"] = self.effort
        return urllib.request.Request(self.base + "/chat/completions", json.dumps(corps).encode(), entetes)

    def completer(self, question):
        try:
            with urllib.request.urlopen(self._requete(question), timeout=self.delai) as reponse:
                texte = json.load(reponse)["choices"][0]["message"]["content"]
        except (OSError, http.client.HTTPException, ValueError, KeyError, IndexError, TypeError) as erreur:
            raise ModeleIndisponible(f"le modèle n'a pas répondu correctement ({type(erreur).__name__})") from erreur
        if not texte:
            raise ModeleIndisponible("le modèle a renvoyé un texte vide")
        return texte

    def echanger(self, messages, outils):
        """Un tour avec des outils. Renvoie le message entier et la raison de fin."""
        try:
            with urllib.request.urlopen(self._requete(messages, tools=outils), timeout=self.delai) as reponse:
                choix = json.load(reponse)["choices"][0]
            return choix["message"], choix["finish_reason"]
        except (OSError, http.client.HTTPException, ValueError, KeyError, IndexError, TypeError) as erreur:
            raise ModeleIndisponible(f"le modèle n'a pas répondu correctement ({type(erreur).__name__})") from erreur

    def structurer(self, messages, schema):
        """Une réponse JSON conforme au schéma."""
        format_attendu = {"type": "json_schema", "json_schema": {"name": "reponse", "strict": True, "schema": schema}}
        try:
            requete = self._requete(messages, response_format=format_attendu, temperature=0, max_tokens=700)
            with urllib.request.urlopen(requete, timeout=self.delai) as reponse:
                return json.loads(json.load(reponse)["choices"][0]["message"]["content"])
        except (OSError, http.client.HTTPException, ValueError, KeyError, IndexError, TypeError) as erreur:
            raise ModeleIndisponible(f"le modèle n'a pas répondu correctement ({type(erreur).__name__})") from erreur

    def diffuser(self, question):
        recu = False
        try:
            # Quitter ce bloc, même à cause d'un lecteur parti, ferme la connexion : le modèle s'arrête.
            with urllib.request.urlopen(self._requete(question, stream=True), timeout=self.delai) as reponse:
                for ligne in reponse:  # Une ligne entière contient toujours des caractères entiers.
                    if not ligne.startswith(b"data:"):
                        continue
                    donnees = ligne[5:].strip()
                    if donnees == b"[DONE]":
                        break
                    bloc = json.loads(donnees)
                    if bloc.get("error"):
                        raise ValueError("erreur dans le flux")
                    for choix in bloc.get("choices", []):
                        if morceau := choix["delta"].get("content"):
                            recu = True
                            yield morceau
                else:
                    raise ValueError("flux coupé avant [DONE]")
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError) as erreur:
            raise ModeleIndisponible(f"la réponse du modèle s'est interrompue ({type(erreur).__name__})") from erreur
        if not recu:
            raise ModeleIndisponible("le modèle a renvoyé un texte vide")


class DepotMemoire:
    def __init__(self):
        self.echanges, self.dates, self.verrou = {}, {}, threading.Lock()

    def reserver(self, cle, question):
        with self.verrou:
            if cle in self.echanges:
                return self.echanges[cle]
            self.echanges[cle], self.dates[cle] = Echange(cle, question), time.time()

    def terminer(self, cle, reponse):
        with self.verrou:
            if cle in self.echanges:                            # Oublié pendant que le modèle répondait : il le reste.
                self.echanges[cle] = Echange(cle, self.echanges[cle].question, reponse)

    def liberer(self, cle):
        with self.verrou:
            self.echanges.pop(cle, None)
            self.dates.pop(cle, None)

    def oublier(self, jours):
        with self.verrou:
            vieux = [cle for cle, date in self.dates.items() if date < time.time() - jours * 86400]
            for cle in vieux:
                del self.echanges[cle], self.dates[cle]
        return len(vieux)

    def lire(self, cle):
        with self.verrou:
            return self.echanges.get(cle)


def couper(prise):
    """Réveille celui qui attend une réponse : pour lui, la connexion vient de tomber."""
    with contextlib.suppress(OSError):
        prise.shutdown(socket.SHUT_RDWR)


class DepotPostgres:
    def __init__(self, adresse, delai=5):
        import psycopg                           # Importés ici : le mode mémoire n'en a pas besoin.
        from psycopg_pool import ConnectionPool
        self.panne, self.delai = psycopg.Error, delai
        self.reserve = ConnectionPool(adresse, min_size=1, max_size=5, timeout=delai, open=True)
        with self.connexion() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS echange (
                cle text PRIMARY KEY, question text NOT NULL, reponse text,
                cree_le timestamptz NOT NULL DEFAULT now())""")

    @contextlib.contextmanager
    def connexion(self):
        """Une connexion pour quelques secondes, pas davantage. Une base gelée ne refuse rien : elle se tait."""
        garde = prise = None
        try:
            with self.reserve.connection() as c:
                prise = socket.socket(fileno=os.dup(c.fileno()))
                garde = threading.Timer(self.delai, couper, [prise])
                garde.start()
                yield c                          # La validation part en sortant du bloc : la garde veille encore.
        except self.panne as erreur:
            raise StockageIndisponible(f"la base ne répond pas ({type(erreur).__name__})") from erreur
        finally:
            if garde:
                garde.cancel()
                prise.close()

    def reserver(self, cle, question):
        with self.connexion() as c:
            # La clé primaire tranche entre deux demandes simultanées, même venues de deux serveurs.
            if c.execute("INSERT INTO echange (cle, question) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                         (cle, question)).rowcount:
                return None
        return self.lire(cle)

    def terminer(self, cle, reponse):
        with self.connexion() as c:
            c.execute("UPDATE echange SET reponse = %s WHERE cle = %s", (reponse, cle))

    def liberer(self, cle):
        with self.connexion() as c:
            c.execute("DELETE FROM echange WHERE cle = %s AND reponse IS NULL", (cle,))

    def oublier(self, jours):
        with self.connexion() as c:
            return c.execute("DELETE FROM echange WHERE cree_le < now() - make_interval(days => %s)", (jours,)).rowcount

    def lire(self, cle):
        with self.connexion() as c:
            ligne = c.execute("SELECT cle, question, reponse FROM echange WHERE cle = %s", (cle,)).fetchone()
        return Echange(*ligne) if ligne else None

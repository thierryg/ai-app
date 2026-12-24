"""Un moteur d'exécution durable, réduit à l'os. Il tient dans une page, et il survit à kill -9."""
import json
import sqlite3
import time


class Ecart(Exception):
    """Le code et le journal ne racontent plus la même histoire."""


class Suspendu(Exception):
    """Le workflow attend quelque chose. On libère la machine, on reprendra plus tard."""


class Moteur:
    def __init__(self, chemin):
        self.base = sqlite3.connect(chemin, isolation_level=None)
        self.base.execute("CREATE TABLE IF NOT EXISTS journal (id TEXT, rang INTEGER, nom TEXT, resultat TEXT, PRIMARY KEY (id, rang))")
        self.base.execute("CREATE TABLE IF NOT EXISTS messages (id TEXT, nom TEXT, contenu TEXT, PRIMARY KEY (id, nom))")

    def lancer(self, ident, workflow, *arguments):
        """Toujours depuis la première ligne, la première fois comme après une panne."""
        return workflow(Contexte(self.base, ident), *arguments)

    def envoyer(self, ident, nom, contenu):
        self.base.execute("INSERT OR IGNORE INTO messages VALUES (?, ?, ?)", (ident, nom, json.dumps(contenu)))

    def journal(self, ident):
        return self.base.execute("SELECT rang, nom, resultat FROM journal WHERE id = ? ORDER BY rang", (ident,)).fetchall()


class Contexte:
    def __init__(self, base, ident):
        self.base, self.ident, self.rang = base, ident, 0

    def etape(self, nom, fonction, *arguments):
        self.rang += 1
        ligne = self.base.execute("SELECT nom, resultat FROM journal WHERE id = ? AND rang = ?", (self.ident, self.rang)).fetchone()
        if ligne:                                            # Déjà fait : on relit le résultat, on n'agit pas.
            if ligne[0] != nom:
                raise Ecart(f"étape {self.rang} : le journal dit « {ligne[0]} », le code demande « {nom} »")
            return json.loads(ligne[1])
        resultat = fonction(*arguments)                      # Jamais fait : on agit…
        self.base.execute("INSERT INTO journal VALUES (?, ?, ?, ?)", (self.ident, self.rang, nom, json.dumps(resultat)))
        return resultat                                      # … puis on note.

    def maintenant(self):
        return self.etape("horloge", time.time)

    def attendre(self, nom):
        def lire():
            ligne = self.base.execute("SELECT contenu FROM messages WHERE id = ? AND nom = ?", (self.ident, nom)).fetchone()
            if not ligne:
                raise Suspendu(nom)
            return json.loads(ligne[0])
        return self.etape(f"message {nom}", lire)

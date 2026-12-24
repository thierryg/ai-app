"""Une exécution s'arrête, attend une personne, puis repart. Voir depart.py pour l'énoncé."""
import json
import secrets
import sqlite3
import threading


class Attentes:
    def __init__(self, fichier, horloge, delai):
        self.horloge, self.delai, self.verrou = horloge, delai, threading.Lock()
        self.base = sqlite3.connect(fichier, check_same_thread=False)
        self.base.execute("CREATE TABLE IF NOT EXISTS attentes (jeton TEXT PRIMARY KEY, dossier TEXT, limite REAL, etat TEXT)")

    def suspendre(self, dossier):
        jeton = secrets.token_urlsafe(32)                        # Celui qui a le lien peut répondre : le lien ne doit pas se deviner.
        with self.verrou, self.base:
            self.base.execute("INSERT INTO attentes VALUES (?, ?, ?, 'attend')", (jeton, json.dumps(dossier), self.horloge() + self.delai))
        return jeton

    def reprendre(self, jeton, accord):
        with self.verrou, self.base:
            ligne = self.base.execute("SELECT dossier, limite, etat FROM attentes WHERE jeton = ?", (jeton,)).fetchone()
            if ligne is None:
                return 404, None
            if ligne[2] == "expiré" or (ligne[2] == "attend" and self.horloge() >= ligne[1]):
                return 410, None
            pris = self.base.execute("UPDATE attentes SET etat = ? WHERE jeton = ? AND etat = 'attend'", ("accepté" if accord else "refusé", jeton)).rowcount
        if not pris:
            return 409, None
        return 200, json.loads(ligne[0]) if accord else None

    def expirees(self):
        with self.verrou, self.base:
            lignes = self.base.execute("UPDATE attentes SET etat = 'expiré' WHERE etat = 'attend' AND limite <= ? RETURNING dossier", (self.horloge(),)).fetchall()
        return [json.loads(dossier) for dossier, in lignes]

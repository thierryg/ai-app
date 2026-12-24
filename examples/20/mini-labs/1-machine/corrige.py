"""Une machine à états persistante. Corrigé."""
import sqlite3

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
        self.base = sqlite3.connect(chemin, isolation_level=None, timeout=10)
        self.base.execute("""CREATE TABLE IF NOT EXISTS histoire (dossier TEXT, rang INTEGER, evenement TEXT, etat TEXT, par TEXT,
                             PRIMARY KEY (dossier, rang))""")   # On n'efface rien : l'état est le dernier fait.

    def _dernier(self, ident):
        return self.base.execute("SELECT rang, etat FROM histoire WHERE dossier = ? ORDER BY rang DESC LIMIT 1", (ident,)).fetchone() or (0, "brouillon")

    def etat(self, ident):
        return self._dernier(ident)[1]

    def avancer(self, ident, evenement, par, depuis=None):
        self.base.execute("BEGIN IMMEDIATE")                     # Lire puis écrire, sans que personne ne s'intercale.
        try:
            rang, etat = self._dernier(ident)
            if depuis is not None and depuis != etat:
                raise Interdit(f"le dossier est passé à « {etat} » entre-temps")
            if (etat, evenement) not in TRANSITIONS:
                raise Interdit(f"« {evenement} » est interdit dans l'état « {etat} »")
            suivant = TRANSITIONS[etat, evenement]
            self.base.execute("INSERT INTO histoire VALUES (?, ?, ?, ?, ?)", (ident, rang + 1, evenement, suivant, par))
            self.base.execute("COMMIT")
            return suivant
        except BaseException:
            self.base.execute("ROLLBACK")
            raise

    def histoire(self, ident):
        return self.base.execute("SELECT evenement, etat, par FROM histoire WHERE dossier = ? ORDER BY rang", (ident,)).fetchall()

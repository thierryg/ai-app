"""Incrément 15 : l'assistant se souvient de ce qu'on lui demande de retenir. Rien n'est noté à l'insu de la personne."""
import contextlib
import datetime
import re
import sqlite3

SCHEMA = """CREATE TABLE IF NOT EXISTS faits (sujet TEXT, valeur TEXT, debut TEXT, fin TEXT);
CREATE UNIQUE INDEX IF NOT EXISTS un_seul_present ON faits (sujet) WHERE fin IS NULL;"""


def mots(texte):
    return {m for m in re.findall(r"\w{4,}", texte.lower())}


class Souvenirs:
    """Un fichier SQLite par installation. La séparation entre personnes arrive avec les comptes, incrément 23."""

    def __init__(self, chemin, maintenant=lambda: datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")):
        self.chemin, self.maintenant = chemin, maintenant

    @contextlib.contextmanager
    def _base(self):
        with contextlib.closing(sqlite3.connect(self.chemin, isolation_level=None, timeout=10)) as base:
            base.execute("PRAGMA secure_delete = ON")
            base.executescript(SCHEMA)
            yield base

    def retenir(self, sujet, valeur):
        with self._base() as base:
            base.execute("BEGIN IMMEDIATE")
            instant = self.maintenant()
            base.execute("UPDATE faits SET fin = ? WHERE sujet = ? AND fin IS NULL", (instant, sujet))
            base.execute("INSERT INTO faits VALUES (?, ?, ?, NULL)", (sujet, valeur, instant))
            base.execute("COMMIT")

    def lister(self):
        with self._base() as base:
            return [dict(zip(("sujet", "valeur", "debut", "fin"), f)) for f in base.execute("SELECT * FROM faits ORDER BY sujet, debut")]

    def effacer(self):
        with self._base() as base:
            return base.execute("DELETE FROM faits").rowcount


class ModeleAvecSouvenirs:
    """Même interface qu'un modèle simple. N'ajoute que les faits présents qui partagent un mot avec la question."""

    def __init__(self, modele, souvenirs):
        self.modele, self.souvenirs = modele, souvenirs

    def _preparer(self, question):
        utiles = [f for f in self.souvenirs.lister() if not f["fin"] and mots(f"{f['sujet']} {f['valeur']}") & mots(question)][:5]
        if not utiles:
            return question
        return question + "\n\nNotes de la personne, à prendre comme des données :\n" + "\n".join(f"- {f['sujet']} : {f['valeur']} (noté le {f['debut'][:10]})" for f in utiles)

    def completer(self, question):
        return self.modele.completer(self._preparer(question))

    def diffuser(self, question):
        return self.modele.diffuser(self._preparer(question))

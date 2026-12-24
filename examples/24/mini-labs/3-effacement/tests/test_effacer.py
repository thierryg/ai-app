"""SOLUTION=…/depart python3 -m unittest discover -s mini-labs/3-effacement/tests"""
import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
import effacer as e  # noqa: E402

CLE = b"cle-des-tests"
SCHEMA = """
CREATE TABLE clients (id TEXT PRIMARY KEY, nom TEXT);
CREATE TABLE documents (id INTEGER PRIMARY KEY, client TEXT, genre TEXT, texte TEXT);
CREATE TABLE fragments (id INTEGER PRIMARY KEY, client TEXT, texte TEXT);
CREATE TABLE cache (question TEXT, fragment INTEGER, reponse TEXT);
CREATE TABLE effacements (empreinte TEXT PRIMARY KEY, date TEXT);
"""


def remplir(db):
    for c, nom in (("C-1", "Léa"), ("C-2", "Karim")):
        db.execute("INSERT INTO clients VALUES (?, ?)", (c, nom))
        db.execute("INSERT INTO documents (client, genre, texte) VALUES (?, 'ticket', ?)", (c, f"{nom} attend son colis"))
        db.execute("INSERT INTO documents (client, genre, texte) VALUES (?, 'facture', ?)", (c, f"{nom} : 42 €"))
        n = db.execute("INSERT INTO fragments (client, texte) VALUES (?, ?)", (c, f"{nom} attend son colis")).lastrowid
        db.execute("INSERT INTO cache VALUES ('Qui attend ?', ?, ?)", (n, f"C'est {nom}."))
    db.commit()


class Effacer(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript(SCHEMA)
        remplir(self.db)
        self.addCleanup(self.db.close)

    def tout(self):
        return " ".join(str(l) for t in ("clients", "documents", "fragments", "cache", "effacements") for l in self.db.execute(f"SELECT * FROM {t}"))

    def test_1_partout_sauf_la_facture(self):
        fait = e.effacer(self.db, "C-1", CLE)
        self.assertEqual({k: fait[k] for k in ("clients", "documents", "fragments", "cache", "conservés")},
                         {"clients": 1, "documents": 1, "fragments": 1, "cache": 1, "conservés": 1})
        self.assertEqual(self.tout().count("Léa"), 1, "seule la facture reste")
        self.assertEqual(self.tout().count("Karim"), 5, "personne d'autre n'est touché")

    def test_2_deux_fois_ne_casse_rien(self):
        e.effacer(self.db, "C-1", CLE)
        self.assertEqual(e.effacer(self.db, "C-1", CLE)["clients"], 0)

    def test_3_la_preuve_ne_nomme_personne(self):
        import hashlib
        e.effacer(self.db, "C-1", CLE)
        preuves = str(self.db.execute("SELECT * FROM effacements").fetchall())
        self.assertGreater(len(preuves), 40, "aucune preuve écrite")
        self.assertNotIn("C-1", preuves)
        self.assertNotIn(hashlib.sha256(b"C-1").hexdigest(), preuves, "ce numéro se devine en une seconde")

    def test_4_la_sauvegarde_la_ramene(self):
        e.effacer(self.db, "C-1", CLE)
        for t in ("clients", "documents", "fragments", "cache"):
            self.db.execute(f"DELETE FROM {t}")
        remplir(self.db)
        self.assertEqual(e.rejouer(self.db, CLE), ["C-1"])
        self.assertEqual(self.tout().count("Léa"), 1)

    def test_5_tout_ou_rien(self):
        self.db.execute("CREATE TRIGGER panne BEFORE DELETE ON clients BEGIN SELECT RAISE(ABORT, 'panne'); END")
        with self.assertRaises(sqlite3.Error):
            e.effacer(self.db, "C-1", CLE)
        self.assertEqual(self.tout().count("Léa"), 5, "une panne ne laisse pas un effacement à moitié fait")


if __name__ == "__main__":
    unittest.main()

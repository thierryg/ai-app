import concurrent.futures
import hashlib
import hmac
import importlib
import json
import os
import pathlib
import sys
import tempfile
import time
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
Portes = importlib.import_module(os.environ.get("MODULE", "corrige")).Portes
CLE = b"cle-de-tp"


def signer(corps):
    return hmac.new(CLE, corps, hashlib.sha256).hexdigest()


class Declencheurs(unittest.TestCase):
    def setUp(self):
        self.faits, self.panne = [], False
        self.p = Portes(CLE, self.traiter)

    def traiter(self, ident, texte, source):
        time.sleep(0.005)
        if self.panne:
            raise ConnectionError("bureau")
        self.faits.append((ident, texte, source))

    def envoyer(self, ident="d-1", texte="FACTURE"):
        corps = json.dumps({"id": ident, "texte": texte}).encode()
        return self.p.webhook(corps, signer(corps))

    def test_signature(self):
        corps = b'{"id": "d-1", "texte": "FACTURE"}'
        self.assertEqual([self.p.webhook(corps, s) for s in ("", "é", "0" * 64, signer(corps + b" "))], [401] * 4)
        self.assertEqual(self.faits, [])
        self.assertEqual(self.p.webhook(corps, signer(corps)), 202)

    def test_illisible(self):
        for corps in (b"bonjour", b"{}", b"[1]", b'{"id": 3, "texte": "x"}'):
            self.assertEqual(self.p.webhook(corps, signer(corps)), 400, corps)
        self.assertEqual(self.faits, [])

    def test_deux_fois_a_la_fois(self):
        with concurrent.futures.ThreadPoolExecutor(8) as p:
            self.assertEqual(set(p.map(lambda _: self.envoyer(), range(8))), {202})
        self.assertEqual(len(self.faits), 1)

    def test_deux_portes(self):
        with tempfile.TemporaryDirectory() as d:
            fichier = pathlib.Path(d, "d-1.txt")
            fichier.write_text("FACTURE", "utf-8")
            pathlib.Path(d, "d-2.txt.part").write_text("FACT", "utf-8")
            for f in sorted(pathlib.Path(d).iterdir()):
                self.p.fichier(f)
        self.envoyer()
        self.assertEqual(self.faits, [("d-1", "FACTURE", "fichier")])

    def test_une_panne_n_efface_rien(self):
        self.panne = True
        with self.assertRaises(ConnectionError):
            self.envoyer()
        self.panne = False
        self.envoyer()
        self.assertEqual(len(self.faits), 1)

    def test_l_horaire_cherche_les_absents(self):
        self.envoyer("d-1")
        self.assertEqual(self.p.horaire(["d-1", "d-2", "d-3"]), ["d-2", "d-3"])
        self.assertEqual(len(self.faits), 1)


if __name__ == "__main__":
    unittest.main()

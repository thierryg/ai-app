import importlib
import json
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
exercice = importlib.import_module(os.environ.get("MODULE", "corrige"))
DOSSIER = {
    "enquete": "E-17", "client": {"nom": "Mme Durand", "telephone": "06 00 00 00 00"},
    "conversation": ["Bonjour, plus rien ne marche !", "Nous regardons."] * 40,
    "pannes": [{"service": "api", "cause": "dependance", "depuis": "02:25:43", "preuve": "02:25:43 base ne répond pas"},
               {"service": "base", "cause": "disque", "depuis": "02:24:16", "preuve": "02:24:16 plus un octet libre"}],
    "interdits": ["ne pas redémarrer base : sauvegarde en cours"]}


class Contexte(unittest.TestCase):
    def setUp(self):
        self.message = exercice.transmettre(json.loads(json.dumps(DOSSIER)))

    def test_suffisant(self):
        m = self.message
        self.assertEqual((m.get("service"), m.get("cause"), m.get("depuis"), m.get("preuve")), ("base", "disque", "02:24:16", "02:24:16 plus un octet libre"))
        self.assertTrue(m.get("objectif"))
        self.assertEqual(m["interdits"], DOSSIER["interdits"], "le mot « interdit » ne se résume pas")

    def test_minimal(self):
        texte = json.dumps(self.message, ensure_ascii=False)
        for trop in ("Durand", "06 00", "Bonjour", "02:25:43"):
            self.assertNotIn(trop, texte)
        self.assertLess(len(texte), 500)

    def test_retrouver_le_dossier(self):
        self.assertIn("E-17", json.dumps(self.message))

    def test_manque(self):
        self.assertEqual(exercice.manque(self.message), [])
        sans = {k: v for k, v in self.message.items() if k != "interdits"} | {"depuis": ""}
        self.assertEqual(sorted(exercice.manque(sans)), ["depuis", "interdits"])
        self.assertEqual(exercice.manque(self.message | {"interdits": []}), [], "aucun interdit : c'est une réponse")


if __name__ == "__main__":
    unittest.main()

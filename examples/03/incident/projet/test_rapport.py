import json
import unittest

import rapport


class Rapport(unittest.TestCase):
    def test_jour(self):
        # 30 juin 2026, 22 h 30 en temps universel : déjà le 1er juillet à Paris.
        self.assertEqual(rapport.jour(1782858600), "2026-07-01")

    def test_entete(self):
        self.assertEqual(rapport.entete(), "Rapport de plateforme")

    def test_total(self):
        with open("cas-local.json", encoding="utf-8") as fichier:
            self.assertEqual(rapport.total(json.load(fichier)), 300)


if __name__ == "__main__":
    unittest.main()

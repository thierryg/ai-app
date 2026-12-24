import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
A = "le chat noir dort sur le grand tapis rouge du salon toute la journée"
TEXTES = {"vieux.md": A, "neuf.md": A + " entière", "autre.md": "la voiture bleue roule vite sur la route du nord"}
DATES = {"vieux.md": "2025-01-01", "neuf.md": "2026-01-01", "autre.md": "2024-01-01"}


class Doublons(unittest.TestCase):
    def test_empreinte_insensible_a_la_forme(self):
        self.assertEqual(m.empreinte("Le  chat, noir."), m.empreinte("le chat noir"))
        self.assertNotEqual(m.empreinte("le chat noir"), m.empreinte("le chat blanc"))

    def test_jaccard(self):
        self.assertAlmostEqual(m.jaccard({1, 2, 3}, {2, 3, 4}), 0.5)

    def test_paires(self):
        self.assertEqual([p[:2] for p in m.paires(TEXTES, 0.8)], [("neuf.md", "vieux.md")])

    def test_le_plus_recent_reste(self):
        self.assertEqual(m.a_ecarter(TEXTES, DATES, 0.8), ["vieux.md"])
        self.assertEqual(m.a_ecarter({"copie-de-a.md": A, "a.md": A}, {"copie-de-a.md": "", "a.md": ""}, 0.8), ["copie-de-a.md"])

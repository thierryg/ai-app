"""Tests de la décision de déploiement. Aucun Docker nécessaire."""
import unittest

import deployer


class Verdict(unittest.TestCase):
    def refuse(self, candidate):
        return deployer.verdict({"bleu": (180, 0.0, 0.3), "vert": candidate}, "bleu", "vert", 0.3)

    def test_saine(self):
        self.assertIsNone(self.refuse((20, 0.0, 0.31)))

    def test_erreurs_et_lenteur(self):
        self.assertIn("erreurs", self.refuse((20, 0.05, 0.31)))
        self.assertIn("p95", self.refuse((20, 0.0, 0.46)))

    def test_silence(self):
        self.assertIn("aucune requête", deployer.verdict({"bleu": (200, 0.0, 0.3)}, "bleu", "vert", 0.3))
        self.assertIn("sans aucune réponse", deployer.verdict({None: (3, 1.0, 9), "vert": (9, 0, 0.3)}, "bleu", "vert", 0.3))


class Aiguillage(unittest.TestCase):
    def test_paliers(self):
        self.assertIn('{ 10% vert; * bleu; }', deployer.configuration("bleu", "vert", 10))
        self.assertIn('{ * vert; }', deployer.configuration("bleu", "vert", 100))
        self.assertTrue(deployer.configuration("vert").startswith("# active=vert "))


if __name__ == "__main__":
    unittest.main()

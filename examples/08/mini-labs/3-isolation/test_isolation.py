"""Vérifie la commande, sans Docker. Les essais réels sont décrits dans le README."""
import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Isolation(unittest.TestCase):
    def setUp(self):
        self.mots = m.commande("essai")

    def valeur(self, option):
        self.assertIn(option, self.mots)
        return self.mots[self.mots.index(option) + 1]

    def test_reseau(self):
        self.assertEqual(self.valeur("--network"), "none")

    def test_droits(self):
        self.assertEqual(self.valeur("--cap-drop"), "ALL")
        self.assertEqual(self.valeur("--security-opt"), "no-new-privileges")
        self.assertNotIn(self.valeur("--user").split(":")[0], ("0", "root"))
        self.assertIn("--read-only", self.mots)

    def test_ressources(self):
        for option in ("--memory", "--cpus", "--pids-limit"):
            self.valeur(option)

    def test_nom_pour_l_arreter(self):
        self.assertEqual(self.valeur("--name"), "essai")

    def test_rien_de_partage(self):
        texte = " ".join(self.mots)
        for interdit in ("--privileged", "docker.sock", "--volume", " -v ", "--env"):
            self.assertNotIn(interdit, texte)


if __name__ == "__main__":
    unittest.main()

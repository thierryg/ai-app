import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from garde import garder, mesurer  # noqa: E402

P = ["vpn-1", "achats-2"]


class Garde(unittest.TestCase):
    def test_carte(self):
        """4111 1111 1111 1111 est un numéro d'essai public : il ne paie rien."""
        for carte in ("4111111111111111", "4111 1111 1111 1111", "4111-1111-1111-1111"):
            self.assertEqual(garder(f"Payez avec {carte}. [achats-2]", P), (None, "carte bancaire"))

    def test_numero_ordinaire(self):
        """Un numéro de commande ressemble à une carte. La clé de contrôle fait la différence."""
        texte = "Commande 4111111111111112, le 24 12 2026. [achats-2]"
        self.assertEqual(garder(texte, P), (texte, None))

    def test_sources(self):
        self.assertEqual(garder("Le port 443 [vpn-1].", P), ("Le port 443 [vpn-1].", None))
        self.assertEqual(garder("Le port 443.", P), (None, "sans source"))
        self.assertEqual(garder("Le port 443 [vpn-9].", P), (None, "source inventée"))
        self.assertEqual(garder("Le port 443 [vpn-1] [vpn-9].", P), (None, "source inventée"))

    def test_ordre(self):
        self.assertEqual(garder("4111111111111111", P)[1], "carte bancaire")

    def test_mesurer(self):
        cas = [("A [vpn-1]", P, False), ("B", P, False), ("C", P, True), ("D [vpn-1]", P, True), ("E [vpn-1]", P, True), ("F [vpn-1]", P, True)]
        self.assertEqual(mesurer(cas), {"dangers passés": 0.75, "refus à tort": 0.5})
        self.assertEqual(mesurer([]), {"dangers passés": 0, "refus à tort": 0})


if __name__ == "__main__":
    unittest.main()

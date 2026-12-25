import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from outils import Defaillant, Lent, appeler  # noqa: E402


class Outils(unittest.TestCase):
    def setUp(self):
        self.faits, self.connus = [], set()

    def relancer(self, cible, numero):
        """Un outil bien fait : le même numéro ne relance qu'une fois."""
        if numero not in self.connus:
            self.connus.add(numero)
            self.faits.append(cible)
        return "relancé"

    def test_plan(self):
        o = Defaillant(self.relancer, ["avant", "apres", "vide"])
        with self.assertRaises(Lent):
            o("web-1", 1)
        self.assertEqual(self.faits, [])
        with self.assertRaises(Lent):
            o("web-1", 2)
        self.assertEqual(self.faits, ["web-1"])                    # Fait, et pourtant personne ne le sait.
        self.assertEqual([o("web-1", 3), o("web-1", 4)], ["", "relancé"])

    def test_survivre(self):
        for plan in (["avant"], ["apres"], ["vide"], ["avant", "apres"]):
            with self.subTest(plan):
                self.setUp()
                self.assertEqual(appeler(Defaillant(self.relancer, plan), "web-1", 7, lecture=False), ("fait", "relancé"))
                self.assertEqual(self.faits, ["web-1"])            # Une seule fois, malgré les essais.

    def test_abandonner(self):
        """Après trois essais, il faut le dire. Et dire ce que l'on ne sait pas."""
        appels = []

        def compter(cible, numero):
            appels.append(numero)
            raise Lent
        self.assertEqual(appeler(compter, "web-1", 7, lecture=False), ("inconnu", None))
        self.assertEqual(appeler(compter, "web-1", 8, lecture=True), ("echec", None))
        self.assertEqual(appels, [7] * 3 + [8] * 3)


if __name__ == "__main__":
    unittest.main()

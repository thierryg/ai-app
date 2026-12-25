import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from procedure import derouler  # noqa: E402


class Monde:
    def __init__(self, *attentes, casse=()):
        self.attentes, self.casse, self.gestes, self.attendu = list(attentes), casse, [], 0

    def lire(self, mesure):
        if "lire" in self.casse and self.gestes:
            raise OSError("mesure indisponible")
        return self.attentes.pop(0) if len(self.attentes) > 1 else self.attentes[0]

    def agir(self, geste):
        self.gestes.append(geste)
        if "agir" in self.casse:
            raise OSError("délai dépassé")

    def attendre(self):
        self.attendu += 1


def oui(quoi, valeur):
    return True


class Procedure(unittest.TestCase):
    def test_repare(self):
        m = Monde(400, 180, 20)
        issue, journal = derouler(m, oui)
        self.assertEqual((issue, m.gestes, m.attendu), ("réparé", ["redémarrer"], 2))
        self.assertEqual(journal, ["avant : 400", "geste : redémarrer la file", "après : 180", "après : 20"])

    def test_l_alerte_est_perimee(self):
        m = Monde(12)
        self.assertEqual((derouler(m, oui)[0], m.gestes), ("inutile", []))

    def test_refus(self):
        m, demandes = Monde(400), []
        self.assertEqual((derouler(m, lambda *a: demandes.append(a))[0], m.gestes), ("refusé", []))
        self.assertEqual(demandes, [("redémarrer la file", 400)])  # La personne voit la valeur, pas seulement le geste.

    def test_cela_n_a_pas_marche(self):
        m = Monde(400)
        issue, journal = derouler(m, oui)
        self.assertEqual((issue, m.gestes, m.attendu, journal[-1]), ("échec", ["redémarrer"], 3, "appeler l'astreinte"))

    def test_la_commande_ne_repond_pas(self):
        issue, journal = derouler(Monde(400, casse=("agir",)), oui)
        self.assertEqual((issue, journal[-3:]), ("échec", ["geste : redémarrer la file", "erreur : délai dépassé", "appeler l'astreinte"]))

    def test_plus_de_mesure(self):
        m = Monde(400, casse=("lire",))
        self.assertEqual((derouler(m, oui)[0], m.gestes), ("échec", ["redémarrer"]))

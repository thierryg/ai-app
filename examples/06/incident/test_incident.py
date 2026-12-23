import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import corrige  # noqa: E402
import relais  # noqa: E402
from reproduire import PHRASE, decouper, flux  # noqa: E402


class Incident(unittest.TestCase):
    def test_la_panne_depend_de_la_taille_des_paquets(self):
        self.assertEqual("".join(relais.relayer(decouper(flux(), 4096))).strip(), PHRASE)
        self.assertNotEqual("".join(relais.relayer(decouper(flux(), 100))).strip(), PHRASE)

    def test_le_correctif_ne_depend_plus_des_paquets(self):
        for taille in range(1, 200):
            self.assertEqual("".join(corrige.relayer(decouper(flux(), taille))).strip(), PHRASE)

    def test_une_coupure_se_voit(self):
        with self.assertRaises(corrige.FluxCoupe):
            list(corrige.relayer(decouper(flux()[:-20], 50)))

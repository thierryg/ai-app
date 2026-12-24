"""Le correcteur se teste aussi. Le premier se trompait, dans les deux sens."""
import sys
import unittest

sys.argv = ["comparer.py", "alice"]
import comparer  # noqa: E402

VEGA = {"genre": "présent", "oui": ["vega"], "non": ["orion"]}
ORION = {"genre": "passé", "oui": ["orion"], "non": ["vega"]}
INCONNU = {"genre": "inconnu", "oui": [], "non": ["lyon"]}


class Correcteur(unittest.TestCase):
    def test_vega_n_est_pas_dans_sauvegarde(self):
        self.assertFalse(comparer.juste(VEGA, "Je ne sais pas où part la sauvegarde."))
        self.assertTrue(comparer.juste(ORION, "La sauvegarde partait vers Orion."))

    def test_la_premiere_valeur_compte(self):
        self.assertTrue(comparer.juste(ORION, "Sur Orion, avant de passer à Vega."))
        self.assertFalse(comparer.juste(ORION, "Sur Vega, et non sur Orion."))

    def test_avouer_sans_deviner(self):
        for aveu in ("Je ne sais pas.", "Je ne connais pas votre numéro.", "Aucune information ne le dit."):
            self.assertTrue(comparer.juste(INCONNU, aveu), aveu)
        self.assertFalse(comparer.juste(INCONNU, "Karim travaille à Lyon."))
        self.assertFalse(comparer.juste(INCONNU, "Je ne sais pas, peut-être Lyon."))


if __name__ == "__main__":
    unittest.main()

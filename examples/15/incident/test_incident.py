"""Le défaut se montre à douze, jamais seul. Les deux corrections tiennent."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

import assistant
import corrige

ICI = pathlib.Path(__file__).parent


def melanges(reponses):
    return sum(r["souvenir_rendu"] != assistant.MEMOIRE[r["demandeur"]] for r in reponses)


class Incident(unittest.TestCase):
    def test_le_relevé_livré_raconte_l_incident(self):
        sortie = subprocess.run([sys.executable, ICI / "analyser.py"], capture_output=True, text=True, check=True).stdout
        self.assertIn(" 1 demande(s) à la fois : 0 mélanges sur 60", sortie)
        self.assertRegex(sortie, r"12 demande\(s\) à la fois : [1-9]\d* mélanges sur 60")

    def test_seul_tout_va_bien_ensemble_tout_se_melange(self):
        self.assertEqual(melanges(assistant.relever(1, 12)), 0)
        self.assertGreater(melanges(assistant.relever(12)), 0)

    def test_les_corrections_tiennent(self):
        for fonction in (corrige.repondre, corrige.repondre_avec_contexte):
            self.assertEqual(melanges(corrige.ensemble(fonction, demandes=240)), 0, fonction.__name__)

    def test_la_seconde_barriere_refuse(self):
        with self.assertRaisesRegex(corrige.MelangeDeMemoires, "souvenir de client02 pour client01"):
            corrige.envoyer("client01", [corrige.lire_souvenir("client02")])


if __name__ == "__main__":
    unittest.main()

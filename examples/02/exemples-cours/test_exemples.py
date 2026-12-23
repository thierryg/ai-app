"""Exécute chaque exemple du cours et vérifie ce que le texte en affirme."""
import pathlib
import re
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).parent


def lancer(nom):
    return subprocess.run([sys.executable, str(ICI / nom)], text=True, capture_output=True, timeout=60, check=True).stdout


class Exemples(unittest.TestCase):
    def test_01(self):
        self.assertEqual(lancer("01_hexagone.py"),
                         "mémoire : [18 caractères reçus]\nHTTP    : Écho : Résume : Un texte.\n")

    def test_02(self):
        sortie = lancer("02_flux_sse.py")
        self.assertIn(r"data: jour\n\n", sortie)
        self.assertGreaterEqual(sortie.count(" ms  "), 4)

    def test_03(self):
        t = [float(x) for x in re.findall(r"([\d.]+) s$", lancer("03_concurrence.py"), re.M)]
        self.assertGreater(t[0], 0.79)
        self.assertLess(max(t[1], t[2]), t[0] / 2)

    def test_04(self):
        lignes = lancer("04_annulation.py").splitlines()
        self.assertEqual((lignes[0], lignes[-1]), ("recherche : terminée", "budget de 0,3 s épuisé"))
        self.assertEqual(sum("annulée" in ligne for ligne in lignes), 2)

    def test_05(self):
        fins = dict(re.findall(r"^(\w+) +\d+ +(\w+)", lancer("05_tempete.py"), re.M))
        self.assertEqual((fins["sans_attente"], fins["exponentielle"]), ("jamais", "jamais"))
        self.assertLess(int(fins["dispersee"]), 60)

    def test_06(self):
        reponses = [ligne for ligne in lancer("06_jsonrpc.py").splitlines() if ligne.startswith("←")]
        self.assertIn('"result": 5', reponses[0])
        for reponse, attendu in zip(reponses[1:], ("-32601", "-32602", "null", "-32700"), strict=True):
            self.assertIn(attendu, reponse)

    def test_07(self):
        sortie = lancer("07_disjoncteur.py")
        self.assertEqual([mot in sortie for mot in ("ouvert", "à l'essai", "10 appels émis sur 16")], [True] * 3, sortie)


if __name__ == "__main__":
    unittest.main()

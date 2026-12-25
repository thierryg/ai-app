"""Les exemples du cours disent ce que le cours affirme."""
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Exemples(unittest.TestCase):
    def sortie(self, nom):
        r = subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, cwd=ICI)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        return r.stdout

    def test_01(self):
        self.assertIn("à partir de 5 128 205 lignes par mois", self.sortie("01_decider.py"))

    def test_02(self):
        s = self.sortie("02_lora.py")
        self.assertIn("rang  8 sur 30 couches :   2442240 nombres appris, 2.3%", s)
        self.assertEqual(s.count("[3.0, 2.0, 4.0, 4.0]"), 2)

    def test_03(self):
        s = self.sortie("03_masque.py")
        self.assertIn("41 jetons, dont 32 masqués", s)
        self.assertIn("'<|im_end|>', '\\n']", s)

    def test_04(self):
        s = self.sortie("04_quatre_bits.py")
        erreurs = [float(l.split("moyenne ")[1].split("%")[0]) for l in s.splitlines() if "erreur moyenne" in l]
        self.assertGreater(erreurs[0], erreurs[1])
        self.assertIn("112.0 Go", s)

    def test_05(self):
        self.assertIn("les DEUX descendent          marge +1.40   perte 0.220", self.sortie("05_preferer.py"))

    def test_06(self):
        lignes = [float(l.split("écart ")[1].split()[0]) for l in self.sortie("06_fusionner.py").splitlines() if "écart" in l]
        self.assertEqual((lignes[0], lignes[2]), (0, 0))
        self.assertLess(lignes[3], 1e-3)
        self.assertGreater(min(lignes[1], lignes[4]), 0.1)

    def test_07(self):
        seul, ensemble, trois = [float(l.split("erreur ")[1]) for l in self.sortie("07_federer.py").splitlines()]
        self.assertLess(ensemble, seul)
        self.assertGreater(trois, 5 * ensemble)


if __name__ == "__main__":
    unittest.main()

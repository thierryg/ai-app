"""Les sept exemples du cours s'exécutent et disent ce que le cours annonce."""
import json
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).parent


def executer(nom):
    return subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, check=True, timeout=30).stdout


class Exemples(unittest.TestCase):
    def test_couches(self):
        sortie = executer("01_couches.py")
        for couche in ("fournisseur", "plateforme", "agent", "infrastructure"):
            self.assertIn(couche, sortie)
        self.assertIn("Google", sortie)

    def test_catalogue_complet(self):
        fiches = json.loads((ICI.parent / "donnees/catalogue.json").read_text())
        self.assertGreater(len(fiches), 150)
        self.assertEqual(len(fiches), len({f["nom"] for f in fiches}))
        self.assertTrue(all(f["verifie_le"] and (f["source"] or f["etat"] == "introuvable") for f in fiches))
        self.assertEqual(next(f for f in fiches if f["nom"] == "Flowise")["etat"], "archivé")

    def test_trois_couches(self):
        self.assertIn("archivé. (2 tours)", executer("02_trois_couches.py"))

    def test_deux_dialectes(self):
        sortie = executer("03_deux_dialectes.py")
        self.assertEqual(sortie.count("'etat_du_depot', {'nom': 'Flowise'}"), 2)

    def test_vitalite(self):
        etats = [ligne.split("  ")[-1].strip() for ligne in executer("04_vitalite.py").splitlines()]
        self.assertEqual([e.split()[-1] for e in etats], ["actif", "actif", "archivé", "inconnu"])
        self.assertIn("peu actif", executer("04_vitalite.py"))

    def test_grille(self):
        self.assertIn("classement : A 4.4, B 4.0", executer("05_grille.py"))

    def test_sensibilite(self):
        sortie = executer("06_sensibilite.py")
        self.assertIn("FRAGILE", sortie)
        self.assertIn("stable", sortie)

    def test_dependances(self):
        sortie = executer("07_dependances.py")
        self.assertIn("sans modèle principal  : résumé de réunions, revue de code\n", sortie)
        self.assertIn("sans modèle de secours : aucun service perdu", sortie)


if __name__ == "__main__":
    unittest.main()

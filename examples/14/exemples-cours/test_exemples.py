"""Chaque exemple s'exécute dans l'environnement de son framework, et montre bien ce que le cours annonce."""
import pathlib
import subprocess
import unittest

ICI = pathlib.Path(__file__).parent
ATTENDUS = [("langgraph", "01_graphe_minimal.py", "{'relire': {'marche': True}}"),
            ("langgraph", "02_reducteur.py", "après avoir vu 2 message(s)"),
            ("langgraph", "03_reprise.py", "['diagnostic', 'purge du disque', 'purge du disque']"),
            ("pydantic", "04_sortie_typee.py", "Bilan(issue='resolu', minutes=12)"),
            ("crewai", "05_equipe.py", "This is the context you're working with:\nLe disque du cache est plein."),
            ("crewai", "06_garde_avalee.py", "RuntimeError   1 appel(s) payé(s)")]


class Exemples(unittest.TestCase):
    def test_sorties(self):
        for environnement, fichier, attendu in ATTENDUS:
            with self.subTest(fichier):
                r = subprocess.run([f"/venv/{environnement}/bin/python", ICI / fichier], capture_output=True, text=True, timeout=120)
                self.assertIn(attendu, r.stdout, r.stderr[-800:])


if __name__ == "__main__":
    unittest.main()

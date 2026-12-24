import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Exemples(unittest.TestCase):
    def attendu(self, nom, *extraits):
        r = subprocess.run([sys.executable, str(ICI / nom)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        for e in extraits:
            self.assertIn(e, r.stdout)

    def test_01(self):
        self.attendu("01_la_conversation_grossit.py", "7080 (7000)", "28140 (7480)", "10140 (1500)")

    def test_02(self):
        self.attendu("02_cinq_organisations.py", "2 messages, réponse : disque plein", "3 messages, réponse : disque plein")

    def test_03(self):
        self.attendu("03_message_fautif.py", "« interdiction » perdu par : resumeur", "redémarrer la base")

    def test_04(self):
        self.attendu("04_une_tache_a2a.py", "TASK_STATE_INPUT_REQUIRED", "TASK_STATE_SUBMITTED", '"heure": "02:24:16"', "cette tâche est terminée")

    def test_05(self):
        self.attendu("05_deux_ecrivains.py", "    Panne du 12. Clients prévenus.", "Cause : disque plein. Clients prévenus.")

    def test_06(self):
        self.attendu("06_la_chaine_fragile.py", "60% | 89%", "15 s | ×2.3")


if __name__ == "__main__":
    unittest.main()

"""Le SDK officiel récent, contre notre serveur Python. Les six autres langages ont été vérifiés de la même façon, voir le cours."""
import os
import pathlib
import subprocess
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent


class Interop(unittest.TestCase):
    def jouer(self, serveur, **env):
        return subprocess.run([sys.executable, str(ICI / "client_officiel.py"), sys.executable, str(serveur)], capture_output=True, text=True, timeout=60,
                              env=os.environ | {"DONNEES": env.pop("dossier", str(ICI / "../donnees")), "SECRET_ETAT": "e"} | env).stdout

    def test_lecture(self):
        for serveur in (ICI / "../solution/python3/serveur.py", ICI / "../incident/serveur_deux_epoques.py"):
            sortie = self.jouer(serveur)
            for attendu in ("version  : 2026-07-28", "orion : arrêté", "True | Service inconnu", "plein à 100 %", "refusé, droit manquant : agir"):
                self.assertIn(attendu, sortie)

    def test_confirmation(self):
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            shutil.copytree(ICI / "../donnees", d, dirs_exist_ok=True)
            sortie = self.jouer(ICI / "../solution/python3/serveur.py", DROITS="lire agir", dossier=d)
            self.assertIn("la personne lit : Redémarrer orion ?", sortie)
            self.assertIn("redémarrage demandé", sortie)


if __name__ == "__main__":
    unittest.main()

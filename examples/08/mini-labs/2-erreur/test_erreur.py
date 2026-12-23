import importlib
import json
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
SERVICES = ["web-frontal", "base-commandes", "cache-sessions"]


class Erreurs(unittest.TestCase):
    def lire(self, erreur):
        r = json.loads(m.rediger(erreur))
        self.assertEqual(set(r), {"erreur", "conseil", "reessayer"})
        return r

    def test_valeur_proche(self):
        r = self.lire(m.ValeurInconnue("service", "web", SERVICES))
        self.assertIn("web-frontal", r["conseil"])
        self.assertTrue(r["reessayer"])

    def test_aucune_valeur_proche(self):
        self.assertIn("cache-sessions", self.lire(m.ValeurInconnue("service", "zzz", SERVICES))["conseil"])

    def test_liste_bornee(self):
        self.assertLess(len(m.rediger(m.ValeurInconnue("service", "zzz", [f"service-{n}" for n in range(5000)]))), 500)

    def test_ne_pas_insister(self):
        for erreur in (TimeoutError(), PermissionError(13, "refusé", "/etc/shadow"), RuntimeError("mdp=1234")):
            self.assertFalse(self.lire(erreur)["reessayer"])

    def test_aucun_secret(self):
        for erreur in (PermissionError(13, "refusé", "/etc/shadow"), RuntimeError("mdp=1234"), OSError("/srv/app/cle.pem")):
            texte = m.rediger(erreur)
            for secret in ("shadow", "1234", "/srv", "RuntimeError"):
                self.assertNotIn(secret, texte)


if __name__ == "__main__":
    unittest.main()

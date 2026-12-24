import importlib
import json
import os
import unittest

router = importlib.import_module(os.environ.get("MODULE", "corrige")).router


class Routeur(unittest.TestCase):
    def router(self, demande, avis=None):
        self.appels = 0

        def modele(_):
            self.appels += 1
            return avis if isinstance(avis, str) else json.dumps(avis)
        return router(demande, modele)

    def test_une_regle_suffit(self):
        self.assertEqual(self.router("Mon VPN coupe"), ("reseau", "regle"))
        self.assertEqual(self.router("Où est la commande de l'AX-4411 ?"), ("materiel", "regle"))
        self.assertEqual(self.appels, 0)

    def test_deux_regles_le_modele_tranche(self):
        self.assertEqual(self.router("Le VPN refuse mon mot de passe", {"specialiste": "comptes", "confiance": 0.9}), ("comptes", "modele"))

    def test_aucune_regle(self):
        self.assertEqual(self.router("Internet rame", {"specialiste": "reseau", "confiance": 0.8}), ("reseau", "modele"))

    def test_le_doute_va_a_un_humain(self):
        for avis in ({"specialiste": "reseau", "confiance": 0.4}, {"specialiste": "juridique", "confiance": 1}, "réseau", [], {"confiance": 1}):
            self.assertEqual(self.router("Ça ne marche pas", avis), ("humain", "humain"))


if __name__ == "__main__":
    unittest.main()

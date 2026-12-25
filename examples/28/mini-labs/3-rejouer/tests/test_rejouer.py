import os
import sys
import unittest

sys.path.insert(0, os.environ["SOLUTION"])
from rejouer import composer, empreinte, rejouer  # noqa: E402

V = {"v1": {"prompt": "Une phrase.", "modele": "petit-1", "index": {"a": "Le port est 443.", "b": "Le port est 80."}}}
E = {"version": "v1", "question": "Quel port ?", "passages": ["a"], "date": "2026-03-02", "modele": "petit-1", "reponse": "Le 443."}
E["empreinte"] = empreinte("Une phrase.\nDate : 2026-03-02\nLe port est 443.\nQuestion : Quel port ?")


class Rejeu(unittest.TestCase):
    def essayer(self, versions=V, reponse="Le 443.", modele="petit-1", **changements):
        self.appels = []
        return rejouer(versions, E | changements, lambda m, d: (self.appels.append((m, d)), (reponse, modele))[1])

    def test_date_du_jour_meme(self):
        self.assertIn("2026-03-02", composer(V["v1"], E))

    def test_identique(self):
        self.assertEqual(self.essayer(), "identique")
        self.assertEqual(self.appels[0][0], "petit-1")
        self.assertEqual(empreinte(self.appels[0][1]), E["empreinte"])

    def test_autre_reponse(self):
        self.assertEqual(self.essayer(reponse="443."), "même demande, autre réponse")

    def test_autre_modele(self):
        self.assertEqual(self.essayer(modele="petit-1.1"), "autre modèle")
        self.assertEqual(self.essayer(modele="petit-1.1", reponse="443."), "autre modèle")

    def test_demande_differente(self):
        """Un index réparé en place : le nom de la version n'a pas changé, son contenu oui. On n'appelle même pas le modèle."""
        autre = {"v1": V["v1"] | {"index": {"a": "Le port est 8443."}}}
        self.assertEqual(self.essayer(autre), "demande différente")
        self.assertEqual(self.appels, [])

    def test_version_perdue(self):
        self.assertEqual(self.essayer({}), "version perdue")
        self.assertEqual(self.essayer({"v1": V["v1"] | {"index": {}}}), "version perdue")


if __name__ == "__main__":
    unittest.main()

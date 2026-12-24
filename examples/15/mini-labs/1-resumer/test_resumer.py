import importlib
import os
import unittest

m = importlib.import_module(os.environ.get("MODULE", "corrige"))
HISTORIQUE = ["Mon dossier est le 4812.", "Bien noté.", "Le serveur s'appelle « atlas ».", "Compris.", "Il fait beau.", "Oui.", "On continue ?", "Allons-y."]


class Resumer(unittest.TestCase):
    def compacter(self, *resumes, historique=HISTORIQUE):
        demandes, reponses = [], list(resumes)
        def modele(demande):
            demandes.append(demande)
            return reponses.pop(0)
        return *m.compacter(historique, modele), demandes

    def test_les_essentiels(self):
        self.assertEqual(m.essentiels(["Dossier 4812, 3,5 Go", "serveur « atlas »"]), {"4812", "3,5", "atlas"})

    def test_un_bon_resume_suffit(self):
        resume, derniers, demandes = self.compacter("Dossier 4812, serveur atlas.")
        self.assertEqual((resume, derniers, len(demandes)), ("Dossier 4812, serveur atlas.", HISTORIQUE[-4:], 1))
        self.assertNotIn("Il fait beau", demandes[0])

    def test_un_oubli_est_redemande_en_le_citant(self):
        resume, _, demandes = self.compacter("Serveur atlas.", "Dossier 4812, serveur atlas.")
        self.assertEqual((resume, len(demandes)), ("Dossier 4812, serveur atlas.", 2))
        self.assertIn("4812", demandes[1].splitlines()[-1])
        self.assertNotIn("atlas", demandes[1].splitlines()[-1])

    def test_au_second_oubli_le_programme_complete(self):
        resume, _, demandes = self.compacter("Rien.", "Toujours rien.")
        self.assertEqual(len(demandes), 2)
        self.assertTrue(resume.startswith("Toujours rien.") and "4812" in resume and "atlas" in resume)

    def test_un_nombre_dans_un_autre_ne_compte_pas(self):
        resume, _, _ = self.compacter("Total 4812.", "Total 4812.", historique=["Code 48", "Total 4812", "a", "b", "c", "d"])
        self.assertRegex(resume, r"\b48\b")

    def test_une_conversation_courte_ne_coute_rien(self):
        self.assertEqual(self.compacter(historique=["Bonjour 12"]), ("", ["Bonjour 12"], []))


if __name__ == "__main__":
    unittest.main()

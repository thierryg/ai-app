import unittest

import analyser


class Incident(unittest.TestCase):
    def setUp(self):
        self.essais = {(e["version"], e["mode"]): e for e in analyser.lire()}

    def test_le_protocole_change_entre_1_8_1_et_1_9_0(self):
        self.assertEqual(analyser.envoi(self.essais["1.8.1", "texte"])["outils"], "texte de la consigne")
        self.assertEqual(analyser.envoi(self.essais["1.9.0", "texte"])["outils"], "champ tools")

    def test_l_ancien_modele_ne_repare_plus_rien(self):
        self.assertEqual(self.essais["1.8.1", "texte"]["monde"], "en marche")
        apres = self.essais["1.9.0", "texte"]
        self.assertEqual((apres["monde"], apres["outils_executes"]), ("en panne", []))
        self.assertIn("Action: lire_etat", apres["resultat"])                       # Aucune erreur : une action rendue comme une réponse.

    def test_la_lecture_servie_par_le_cache(self):
        for version, lectures in (("1.15.0", 1), ("1.15.54", 2)):
            self.assertEqual(self.essais[version, "natif"]["outils_executes"].count("lire_etat"), lectures)


if __name__ == "__main__":
    unittest.main()

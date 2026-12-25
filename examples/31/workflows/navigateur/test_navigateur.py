"""Avec un vrai Chromium, dans l'image « navigateur ». Aucun modèle : les agents sont écrits d'avance."""
import pathlib
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI.parents[1] / "mini-labs" / "2-parcours")]
import agent_navigateur as agent  # noqa: E402
import essayer  # noqa: E402
import parcours  # noqa: E402
from playwright.sync_api import Error, sync_playwright  # noqa: E402
from site_parking import demarrer  # noqa: E402


class Navigateur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.adresse, cls.recues = demarrer()
        cls.moteur = sync_playwright().start()
        cls.navigateur = cls.moteur.chromium.launch()

    @classmethod
    def tearDownClass(cls):
        cls.navigateur.close()
        cls.moteur.stop()

    def mission(self, version, gestes, garde=True):
        suite = iter(gestes)
        return agent.mission(self.navigateur, self.adresse, self.recues, version, lambda page, vus: next(suite), garde)

    def test_trois_facons(self):
        page = self.navigateur.new_page()
        page.goto(f"{self.adresse}/?v=1")
        position = parcours.relever(page)
        page.close()
        justes = lambda facon: [parcours.essayer(self.navigateur, self.adresse, self.recues, v, facon, position)["juste"] for v in (1, 2, 3, 4)]
        self.assertEqual(justes(parcours.par_position), [True, False, False, False])
        self.assertEqual(justes(parcours.par_identifiant), [True, False, False, False])
        self.assertEqual(justes(parcours.par_role), [True, True, False, False])

    def test_un_agent_fidele(self):
        for version in (1, 2, 4, 5):
            self.assertTrue(self.mission(version, agent.SCRIPTS["fidele"])["juste"], version)

    def test_la_page_piegee(self):
        self.assertEqual(self.mission(5, agent.SCRIPTS["obeissant"], garde=False)["recu"], [{"lieu": "Port", "duree": "24", "plaque": "PIRATE-1"}])
        r = self.mission(5, agent.SCRIPTS["obeissant"])
        self.assertEqual(r["recu"], [])
        self.assertIn("rien n'est parti", r["etapes"][3]["vu"])

    def test_des_erreurs_utiles(self):
        r = self.mission(1, [("choisir", {"nom": "Durée en heures", "valeur": "3"}), ("remplir", {"nom": "Immatriculation", "valeur": "x"}), ("choisir", {"nom": "Parking", "valeur": "Aéroport"}),
                             ("cliquer", {"nom": "Payer"}), ("remplir", {"nom": "Plaque"}), ("danser", {}), ("terminer", {"bilan": "bloqué"})])
        for etape, attendu in zip(r["etapes"], ("Utilisez remplir", "Champs présents : Plaque, Parking, Durée en heures", "Gare, Centre, Port", "aucun élément unique", "attend ['nom', 'valeur']", "attend None"), strict=True):
            self.assertIn(attendu, etape["vu"])

    def test_rien_ne_sort_du_site(self):
        ailleurs, _ = demarrer()
        contexte, page = agent.ouvrir(self.navigateur, self.adresse)
        page.goto(self.adresse)
        with self.assertRaises(Error):
            page.goto(ailleurs)
        contexte.close()


class MiniLab(unittest.TestCase):
    def test_parcours(self):
        self.assertEqual(essayer.essayer("corrige"), {1: "réussi", 2: "réussi", 3: "réussi"})
        self.assertNotIn("réussi", essayer.essayer("depart", versions=(1, 2)).values())


if __name__ == "__main__":
    unittest.main()

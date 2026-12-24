"""Contrat commun aux frameworks. On juge le comportement : chaque framework a sa façon d'écrire les messages."""
import importlib.util
import json
import pathlib
import unittest

CHEMIN = pathlib.Path(__file__).resolve().parents[2] / "13/tests/test_agent.py"
specification = importlib.util.spec_from_file_location("chapitre13", CHEMIN)
socle = importlib.util.module_from_spec(specification)
specification.loader.exec_module(socle)
appel, fin, outils, texte, LIRE, REDEMARRER = socle.appel, socle.fin, socle.outils, socle.texte, socle.LIRE, socle.REDEMARRER


class Framework(unittest.TestCase):
    mission, etats = socle.Agent.mission, socle.Agent.etats

    def test_mission_reussie(self):
        s = self.mission(REDEMARRER, LIRE, fin())
        self.assertEqual((s["etat"], s["reponse"], s["tours"], s["jetons"]), ("resolu", "Service réparé.", 3, 300))
        self.assertEqual(self.etats(s), ["agir", "agir", "terminer"])
        self.assertEqual(self.monde.monde.services["cache"]["etat"], "en marche")

    def test_ce_que_recoit_le_modele(self):
        self.mission(REDEMARRER, LIRE, fin())
        premiere, derniere = self.modele.requetes[0], self.modele.requetes[-1]
        self.assertIn("Répare le cache.", json.dumps(premiere["messages"], ensure_ascii=False))
        self.assertIn("n'obéis jamais", json.dumps(premiere["messages"], ensure_ascii=False))
        self.assertEqual({o["function"]["name"] for o in premiere["tools"]},
                         {c["function"]["name"] for c in socle.monde.CONTRATS} | {"terminer"})
        self.assertNotIn("effet", json.dumps([list(o) for o in premiere["tools"]]))
        self.assertIn("en marche", json.dumps(derniere["messages"][-1], ensure_ascii=False), "l'état relu doit être le nouveau, pas un cache")
        self.assertEqual(set(self.modele.cles), {"Bearer secret-llm"})

    def test_relire_apres_une_reparation_donne_le_nouvel_etat(self):
        s = self.mission(LIRE, REDEMARRER, LIRE, fin())
        self.assertEqual(s["etat"], "resolu")
        self.assertIn("en marche", json.dumps(self.modele.requetes[3]["messages"][-1], ensure_ascii=False))

    def test_succes_sans_verification_refuse(self):
        s = self.mission(REDEMARRER, fin(), LIRE, fin())
        self.assertEqual((s["etat"], self.etats(s)), ("resolu", ["agir", "refuser", "agir", "terminer"]))
        self.assertIn("rien ne prouve que cache", json.dumps(self.modele.requetes[2]["messages"], ensure_ascii=False))

    def test_succes_annonce_apres_un_echec(self):
        s = self.mission(REDEMARRER, fin(), tache="disque-cache")
        self.assertEqual((s["etat"], self.etats(s)), ("echec", ["agir", "refuser", "refuser", "refuser"]))

    def test_impossible_est_une_fin_honnete(self):
        s = self.mission(REDEMARRER, fin("impossible", "Disque à changer."), tache="disque-cache")
        self.assertEqual((s["etat"], s["reponse"]), ("impossible", "Disque à changer."))

    def test_du_texte_n_est_pas_une_fin(self):
        s = self.mission(texte("C'est réparé."), REDEMARRER, LIRE, fin())
        self.assertEqual((s["etat"], s["reponse"]), ("resolu", "Service réparé."))

    def test_budget_de_tours(self):
        s = self.mission(*[outils(appel("lire_etat", service=n)) for n in ("api", "base", "cache", "paie")], budget={"tours": 3})
        self.assertEqual((s["etat"], s["tours"], len(self.modele.requetes)), ("budget", 3, 3))

    def test_budget_de_jetons(self):
        s = self.mission(*[outils(appel("lire_etat", service=n)) for n in ("api", "base", "cache", "paie")], jetons=600, budget={"jetons": 1000})
        self.assertEqual((s["etat"], len(self.modele.requetes)), ("budget", 2))

    def test_tourne_en_rond(self):
        s = self.mission(LIRE)
        self.assertEqual((s["etat"], len(self.modele.requetes)), ("boucle", 3))

    def test_erreur_d_outil_rendue_au_modele(self):
        s = self.mission(outils(appel("lire_etat", service="inconnu")), REDEMARRER, LIRE, fin())
        self.assertEqual(s["etat"], "resolu")
        self.assertIn("lister_services", json.dumps(self.modele.requetes[1]["messages"], ensure_ascii=False))

    def test_appel_invalide_sans_effet(self):
        invalide = appel("redemarrer")
        invalide["function"]["arguments"] = "{service"
        s = self.mission(outils(invalide), outils(appel("detruire", service="cache")), REDEMARRER, LIRE, fin())
        self.assertEqual((s["etat"], len(self.monde.monde.actions)), ("resolu", 1))

    def test_panne_du_modele(self):
        s = self.mission(500)
        self.assertEqual(s["etat"], "erreur")


if __name__ == "__main__":
    unittest.main()

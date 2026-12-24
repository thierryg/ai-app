"""Incrément 13 : l'agent borné, sans réseau ni vrai modèle."""
import json
import pathlib
import tempfile
import unittest

from assistant import adaptateurs, agent, documents, domaine, outils
from test_outils import Recitant, appel


class Documents:
    def chercher(self, question):
        if question == "panne":
            raise domaine.ModeleIndisponible("la recherche documentaire ne répond pas")
        return [{"id": "a", "titre": "Astreinte", "texte": "Une panne de priorité 1 se traite en 15 minutes."}]


def fin(issue="trouve", reponse="15 minutes.", preuves=("se traite en 15 minutes",)):
    return [appel("terminer", {"issue": issue, "reponse": reponse, "preuves": list(preuves)})]


CHERCHER = [appel("chercher_documents", {"question": "délai d'une priorité 1 ?"})]


class AgentBorne(unittest.TestCase):
    def demander(self, *tours, **limites):
        temporaire = tempfile.TemporaryDirectory()
        self.addCleanup(temporaire.cleanup)
        (pathlib.Path(temporaire.name) / "web.log").write_text("démarrage\ndisque plein sur /var\n")
        self.modele, self.journal = Recitant(*tours), []
        systeme = outils.OutilsSysteme(temporaire.name, ["web"], ["echo", "failed"])
        conducteur = agent.Agent(self.modele, systeme, Documents(), journal=self.journal.append, **limites)
        return domaine.Assistant(conducteur, adaptateurs.DepotMemoire()).demander("cle-0001", "Et la panne ?")[0].reponse

    def test_croise_journal_et_document(self):
        lire = [appel("lire_journal", {"fichier": "web.log", "lignes": 5}, "a2")]
        reponse = self.demander(CHERCHER, lire, fin(preuves=["se traite en 15 minutes", "disque plein sur /var"]))
        self.assertIn("- « disque plein sur /var »", reponse)
        self.assertEqual([l["etat"] for l in self.journal], ["agir", "agir", "terminer"])

    def test_preuve_inventee_refusee_puis_corrigee(self):
        self.assertIn("15 minutes", self.demander(CHERCHER, fin(preuves=["sous 48 heures"]), fin()))
        self.assertEqual([l["etat"] for l in self.journal], ["agir", "refuser", "terminer"])

    def test_sans_preuve_jamais_de_reponse(self):
        with self.assertRaisesRegex(domaine.ModeleIndisponible, "conclure"):
            self.demander(fin())
        with self.assertRaisesRegex(domaine.ModeleIndisponible, "conclure"):
            self.demander("Je pense que tout va bien.")

    def test_absent(self):
        self.assertEqual(self.demander(CHERCHER, fin("absent", "", [])), documents.ABSENT)

    def test_panne_d_outil_rendue_au_modele(self):
        self.assertEqual(self.demander([appel("chercher_documents", {"question": "panne"})], fin("absent")), documents.ABSENT)
        self.assertTrue(self.journal[0]["erreur"])

    def test_limites(self):
        with self.assertRaisesRegex(domaine.ModeleIndisponible, "rond"):
            self.demander(CHERCHER)
        differents = [[appel("lire_journal", {"fichier": "web.log", "lignes": n})] for n in range(1, 20)]
        with self.assertRaisesRegex(domaine.ModeleIndisponible, "conclure"):
            self.demander(*differents, tours=4)
        self.assertEqual(self.journal[-1], {"tour": 4, "etat": "arrete", "raison": "tours"})
        with self.assertRaisesRegex(domaine.ModeleIndisponible, "durée"):
            self.demander(CHERCHER, secondes=-1)


if __name__ == "__main__":
    unittest.main()

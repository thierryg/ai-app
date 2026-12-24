import json
import os
import pathlib
import sys
import tempfile
import threading
import unittest

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command

EXEMPLES = pathlib.Path(__file__).resolve().parents[3]
sys.path[:0] = [str(EXEMPLES / "13/monde"), str(EXEMPLES / "14/exemples-cours")]
import monde  # noqa: E402
import recite  # noqa: E402

os.environ["LLM_MODEL"] = "recite"
import graphe  # noqa: E402

REGLES = json.loads((EXEMPLES / "13/donnees/agent.json").read_text(encoding="utf-8"))
REDEMARRER, LIRE = recite.outil("redemarrer", service="cache"), recite.outil("lire_etat", service="cache")


def fin(issue):
    return recite.outil("terminer", issue=issue, compte_rendu="Fait.")


class Accord(unittest.TestCase):
    def setUp(self):
        self.serveur = monde.servir()
        self.serveur.monde = monde.Monde("simple")
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)
        graphe.metier.OUTILS = f"http://127.0.0.1:{self.serveur.server_address[1]}"
        self.base = str(pathlib.Path(tempfile.mkdtemp()) / "etats.sqlite")

    def lancer(self, entree):
        """Un programme neuf à chaque appel : il ne partage que le fichier SQLite avec le précédent."""
        with SqliteSaver.from_conn_string(self.base) as memoire:
            application = graphe.construire(REGLES, memoire)
            application.invoke(entree, graphe.reglage("m1"))
            return graphe.lire(application, "m1")

    def test_rien_ne_bouge_sans_accord_puis_reprise(self):
        os.environ["LLM_BASE_URL"], recues = recite.modele(REDEMARRER, LIRE, fin("resolu"))
        etat = self.lancer(graphe.depart("Répare le cache.", REGLES["consigne"]))
        self.assertEqual((etat["suivant"], etat["attente"]), (["approuver"], [[{"outil": "redemarrer", "service": "cache"}]]))
        self.assertEqual(self.serveur.monde.actions, [])
        etat = self.lancer(Command(resume=True))
        self.assertEqual((etat["fin"]["issue"], etat["suivant"], len(self.serveur.monde.actions)), ("resolu", [], 1))
        self.assertEqual(etat["chemin"], ["decider", "approuver", "agir", "decider", "agir", "decider", "agir"])
        self.assertEqual(len(recues), 3)                         # La reprise n'a pas repayé le premier appel.

    def test_un_refus_est_rendu_au_modele(self):
        os.environ["LLM_BASE_URL"], recues = recite.modele(REDEMARRER, fin("impossible"))
        self.lancer(graphe.depart("Répare le cache.", REGLES["consigne"]))
        etat = self.lancer(Command(resume=False))
        self.assertEqual((etat["fin"]["issue"], self.serveur.monde.actions), ("impossible", []))
        self.assertIn("refusé par une personne", recues[1]["messages"][-1]["content"])


if __name__ == "__main__":
    unittest.main()

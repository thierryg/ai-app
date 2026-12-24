import importlib
import os
import unittest

module = importlib.import_module(os.environ.get("MODULE", "corrige"))


class Serveur:
    """Un service, avec une ou plusieurs causes de panne. Chaque geste est noté."""

    def __init__(self, *causes):
        self.causes, self.gestes = list(causes), []

    def outils(self):
        def geste(nom, cause):
            def agir(service):
                self.gestes.append(nom)
                if self.causes and self.causes[0] == cause:
                    self.causes.pop(0)
            return agir
        return {"lire_journal": lambda s: self.causes[0], "lire_etat": lambda s: "en panne" if self.causes else "en marche",
                "purger_disque": geste("purger_disque", "disque plein"), "redemarrer": geste("redemarrer", "arrêté")}


class Graphe(unittest.TestCase):
    def test_une_cause(self):
        s = Serveur("arrêté")
        self.assertEqual((module.lancer(s.outils(), "cache"), s.gestes), ("resolu", ["redemarrer"]))

    def test_deux_causes_un_cycle(self):
        s = Serveur("disque plein", "arrêté")
        self.assertEqual((module.lancer(s.outils(), "cache"), s.gestes), ("resolu", ["purger_disque", "redemarrer"]))

    def test_cause_inconnue_aucun_geste(self):
        s = Serveur("disque physique mort")
        self.assertEqual((module.lancer(s.outils(), "base"), s.gestes), ("impossible", []))

    def test_le_cycle_a_une_fin(self):
        s = Serveur("arrêté")
        outils = {**s.outils(), "redemarrer": lambda service: s.gestes.append("redemarrer")}      # Sans aucun effet.
        self.assertEqual((module.lancer(outils, "cache"), len(s.gestes)), ("impossible", 3))

    def test_trois_noeuds(self):
        noeuds = set(module.construire(Serveur("arrêté").outils()).get_graph().nodes) - {"__start__", "__end__"}
        self.assertEqual(noeuds, {"diagnostiquer", "reparer", "verifier"})


if __name__ == "__main__":
    unittest.main()

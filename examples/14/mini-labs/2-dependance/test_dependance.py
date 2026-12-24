import importlib
import os
import unittest

from pydantic_ai import models
from pydantic_ai.messages import ModelResponse, ToolCallPart
from pydantic_ai.models.function import FunctionModel

module = importlib.import_module(os.environ.get("MODULE", "corrige"))
models.ALLOW_MODEL_REQUESTS = False                              # Un vrai appel ferait échouer le test.


class Monde:
    def __init__(self, repare=True):
        self.etats, self.gestes, self.repare = {"cache": "en panne", "paie": "en panne"}, [], repare

    def etat(self, service):
        return self.etats[service]

    def redemarrer(self, service):
        self.gestes.append(service)
        if self.repare:
            self.etats[service] = "en marche"


def reciter(*appels):
    """Un modèle qui joue une partition. Rend aussi ce qu'il a lu."""
    lus = []

    def repondre(messages, info):
        lus.append(str(messages[-1].parts[-1].content))
        nom, arguments = appels[len(lus) - 1]
        return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name if nom == "bilan" else nom, arguments)])
    return FunctionModel(repondre), lus


class Dependance(unittest.TestCase):
    def lancer(self, monde, *appels):
        modele, lus = reciter(*appels)
        bilan = module.agent.run_sync("Répare le cache.", model=modele, deps=module.Contexte(monde, frozenset({"cache"}))).output
        return bilan, lus

    def test_reparation(self):
        monde = Monde()
        bilan, lus = self.lancer(monde, ("lire_etat", {"service": "cache"}), ("redemarrer", {"service": "cache"}),
                                 ("bilan", {"service": "cache", "issue": "resolu"}))
        self.assertEqual((bilan.issue, monde.gestes, lus[1]), ("resolu", ["cache"], "en panne"))

    def test_service_interdit(self):
        monde = Monde()
        _, lus = self.lancer(monde, ("redemarrer", {"service": "paie"}), ("bilan", {"service": "cache", "issue": "impossible"}))
        self.assertEqual(monde.gestes, [])
        self.assertIn("cache", lus[1])                           # Le refus dit quoi faire.

    def test_faux_succes_refuse(self):
        bilan, lus = self.lancer(Monde(repare=False), ("redemarrer", {"service": "cache"}), ("bilan", {"service": "cache", "issue": "resolu"}),
                                 ("bilan", {"service": "cache", "issue": "impossible"}))
        self.assertEqual((bilan.issue, len(lus)), ("impossible", 3))


if __name__ == "__main__":
    unittest.main()

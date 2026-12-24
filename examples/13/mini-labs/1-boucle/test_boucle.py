import importlib
import json
import os
import unittest

boucler = importlib.import_module(os.environ.get("MODULE", "corrige")).boucler


def appel(nom, identifiant="a1", **arguments):
    return {"id": identifiant, "nom": nom, "arguments": arguments}


class Recitant:
    def __init__(self, *messages):
        self.messages, self.recus = list(messages), []

    def __call__(self, messages):
        self.recus.append([dict(m) for m in messages])
        return self.messages.pop(0) if len(self.messages) > 1 else self.messages[0]


OUTILS = {"additionner": lambda a, b: a + b, "diviser": lambda a, b: a / b}


class Boucle(unittest.TestCase):
    def test_reponse_directe(self):
        self.assertEqual(boucler(Recitant({"role": "assistant", "content": "Bonjour."}), OUTILS, "Salut"), "Bonjour.")

    def test_un_outil(self):
        m = Recitant({"role": "assistant", "tool_calls": [appel("additionner", a=2, b=3)]}, {"role": "assistant", "content": "5"})
        self.assertEqual(boucler(m, OUTILS, "2 + 3 ?"), "5")
        self.assertEqual([x["role"] for x in m.recus[1]], ["user", "assistant", "tool"])
        self.assertEqual((m.recus[1][2]["tool_call_id"], json.loads(m.recus[1][2]["content"])), ("a1", 5))

    def test_l_erreur_est_une_observation(self):
        for demande in (appel("diviser", a=1, b=0), appel("racine", a=4)):
            m = Recitant({"role": "assistant", "tool_calls": [demande]}, {"role": "assistant", "content": "Impossible."})
            self.assertEqual(boucler(m, OUTILS, "?"), "Impossible.")
            self.assertIn("erreur", m.recus[1][2]["content"])

    def test_il_s_arrete(self):
        m = Recitant({"role": "assistant", "tool_calls": [appel("additionner", a=1, b=1)]})
        self.assertIsNone(boucler(m, OUTILS, "?", tours_max=3))
        self.assertEqual(len(m.recus), 3)


if __name__ == "__main__":
    unittest.main()

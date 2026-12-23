import copy
import importlib
import os
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent))
vers_messages = importlib.import_module(os.environ.get("MODULE", "corrige")).vers_messages


def appel(identifiant, nom, arguments):
    return {"id": identifiant, "type": "function", "function": {"name": nom, "arguments": arguments}}


CONVERSATION = [
    {"role": "system", "content": "Réponds en français."},
    {"role": "user", "content": "Flowise et n8n sont-ils actifs ?"},
    {"role": "assistant", "content": None, "tool_calls": [appel("a1", "etat", '{"nom": "Flowise"}'),
                                                          appel("a2", "etat", '{"nom": "n8n"}')]},
    {"role": "tool", "tool_call_id": "a1", "content": "archivé"},
    {"role": "tool", "tool_call_id": "a2", "content": "actif"},
]


class Dialectes(unittest.TestCase):
    def setUp(self):
        self.demande = vers_messages("modele", copy.deepcopy(CONVERSATION))

    def test_texte_simple(self):
        demande = vers_messages("m", [{"role": "user", "content": "Bonjour"}], 50)
        self.assertEqual(demande, {"model": "m", "max_tokens": 50, "messages": [{"role": "user", "content": "Bonjour"}]})

    def test_consigne_hors_des_messages(self):
        self.assertEqual(self.demande.get("system"), "Réponds en français.")
        self.assertNotIn("system", [m["role"] for m in self.demande["messages"]])

    def test_arguments_decodes(self):
        blocs = self.demande["messages"][1]["content"]
        self.assertEqual(blocs[0], {"type": "tool_use", "id": "a1", "name": "etat", "input": {"nom": "Flowise"}})

    def test_resultats_paralleles_dans_un_seul_message(self):
        self.assertEqual([m["role"] for m in self.demande["messages"]], ["user", "assistant", "user"])
        self.assertEqual([b["tool_use_id"] for b in self.demande["messages"][2]["content"]], ["a1", "a2"])

    def test_texte_et_appel_ensemble(self):
        messages = [{"role": "user", "content": "?"},
                    {"role": "assistant", "content": "Je vérifie.", "tool_calls": [appel("a", "etat", "{}")]}]
        self.assertEqual([b["type"] for b in vers_messages("m", messages)["messages"][1]["content"]], ["text", "tool_use"])


if __name__ == "__main__":
    unittest.main()

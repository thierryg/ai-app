import importlib
import json
import os
import pathlib
import sys
import unittest

import jsonschema

ICI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
exercice = importlib.import_module(os.environ.get("MODULE", "corrige"))
SCHEMA = json.loads((ICI / "../../tests/a2a-1.0.json").read_text(encoding="utf-8"))
URL = "https://traduction.test/a2a"


class Carte(unittest.TestCase):
    def setUp(self):
        self.carte = exercice.carte(URL)

    def test_elle_suit_le_schema_officiel(self):
        jsonschema.validate(self.carte, {"$ref": "#/$defs/AgentCard", "$defs": SCHEMA["$defs"]}, cls=jsonschema.Draft202012Validator)
        for champ in ("name", "description", "supportedInterfaces", "version", "capabilities", "defaultInputModes", "defaultOutputModes", "skills"):
            self.assertTrue(champ in self.carte, f"« {champ} » est obligatoire")

    def test_elle_dit_comment_parler(self):
        self.assertEqual(self.carte["supportedInterfaces"][0], {"url": URL, "protocolBinding": "JSONRPC", "protocolVersion": "1.0"})
        self.assertEqual([s["httpAuthSecurityScheme"]["scheme"] for s in self.carte["securitySchemes"].values()], ["Bearer"])
        self.assertTrue(self.carte["securityRequirements"])
        self.assertFalse(self.carte["capabilities"].get("streaming", False))

    def test_elle_aide_a_choisir(self):
        self.assertGreater(len(self.carte["description"]), 60, "dites aussi ce qu'il ne fait pas")
        self.assertTrue(all(s["tags"] and s["description"] for s in self.carte["skills"]))
        etiquettes = [e for s in self.carte["skills"] for e in s["tags"]]
        self.assertTrue({"vers:en", "vers:es"} <= set(etiquettes), "une étiquette « vers:… » par langue")

    def test_choisir(self):
        autre = {"skills": [{"tags": ["vers:en"]}], "supportedInterfaces": [{"url": "x", "protocolBinding": "GRPC", "protocolVersion": "1.0"}]}
        self.assertEqual(exercice.choisir([{}, autre, self.carte], "vers:en"), URL)
        self.assertIsNone(exercice.choisir([autre], "vers:en"))
        self.assertIsNone(exercice.choisir([self.carte], "vers:de"))


if __name__ == "__main__":
    unittest.main()

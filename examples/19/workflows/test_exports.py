"""Les exports livrés, relus sans démarrer aucune plateforme."""
import json
import pathlib
import re
import unittest

ICI = pathlib.Path(__file__).resolve().parent
EXPORTS = {n: (ICI / n).read_text("utf-8") for n in ("n8n/documents.json", "node-red/flows.json", "activepieces/documents.json", "langflow/flux/documents.json", "dify/documents.yaml")}


class Exports(unittest.TestCase):
    def test_aucun_secret(self):
        for nom, texte in EXPORTS.items():
            self.assertIsNone(re.search(r"Bearer |sk-[A-Za-z0-9]{8}|app-[A-Za-z0-9]{20}|cle-de-tp", texte), nom)

    def test_le_code_lisible_est_celui_de_l_export(self):
        flux = json.loads(EXPORTS["n8n/documents.json"])
        codes = [n["parameters"].get("jsCode", "").strip() for n in flux["nodes"]]
        for fichier in (ICI / "n8n").glob("*.js"):
            self.assertIn(fichier.read_text("utf-8").strip(), codes, fichier.name)
        flux = json.loads(EXPORTS["langflow/flux/documents.json"])
        codes = [n["data"]["node"]["template"].get("code", {}).get("value", "").strip() for n in flux["data"]["nodes"]]
        for fichier in (ICI / "langflow/composants").glob("*.py"):
            self.assertIn(fichier.read_text("utf-8").strip(), codes, fichier.name)

    def test_la_corbeille_ne_se_tait_pas(self):
        """Son échec doit arriver jusqu'à l'expéditeur."""
        [n] = [n for n in json.loads(EXPORTS["n8n/documents.json"])["nodes"] if n["name"] == "Corbeille"]
        self.assertEqual(n["onError"], "continueErrorOutput")
        self.assertRegex(EXPORTS["activepieces/documents.json"], r'(?s)"name": "corbeille".*?"continueOnFailure": \{\s*"value": false')


if __name__ == "__main__":
    unittest.main()

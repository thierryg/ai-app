import base64
import importlib
import os
import pathlib
import sys
import unittest

ICI = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(ICI), str(ICI / "../../solution/python3")]
import serveur  # noqa: E402

exercice = importlib.import_module(os.environ.get("MODULE", "corrige"))
os.environ["DONNEES"] = str(ICI / "../../donnees")


class Message(unittest.TestCase):
    def test_le_serveur_l_accepte(self):
        m = exercice.message(12, "etat_service", {"service": "vega"})
        statut, r = serveur.traiter(m, {"nom": "vous", "droits": ["lire"]})
        self.assertEqual((statut, r.get("id")), (200, 12), r)
        self.assertEqual(r["result"]["content"][0]["text"], "vega : actif")

    def test_les_entetes_redisent_le_corps(self):
        h = exercice.entetes(exercice.message(1, "etat_service", {}))
        self.assertEqual((h.get("MCP-Protocol-Version"), h.get("Mcp-Method"), h.get("Mcp-Name")), ("2026-07-28", "tools/call", "etat_service"))
        self.assertTrue({"application/json", "text/event-stream"} <= {x.strip() for x in h.get("Accept", "").split(",")})

    def test_un_nom_accentue(self):
        nom = exercice.entetes(exercice.message(1, "état", {})).get("Mcp-Name", "")
        self.assertTrue(nom.isascii() and nom.startswith("=?base64?") and nom.endswith("?="), nom)
        self.assertEqual(base64.b64decode(nom[9:-2]).decode(), "état")


if __name__ == "__main__":
    unittest.main()

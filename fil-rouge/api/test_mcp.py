"""Incrément 16 : les outils de l'assistant, vus par un hôte MCP. Sans réseau ni modèle."""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

P = "io.modelcontextprotocol/"


def demande(methode, version="2026-07-28", **params):
    return {"jsonrpc": "2.0", "id": 1, "method": methode, "params": params | {"_meta": {P + "protocolVersion": version, P + "clientCapabilities": {}}}}


class ServeurMcp(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dossier = pathlib.Path(d.name)
        (self.dossier / "web.log").write_text("démarrage\ndisque plein\n")
        (self.dossier / "secret.txt").write_text("SECRET")

    def dire(self, *messages):
        r = subprocess.run([sys.executable, "-m", "assistant.mcp"], cwd=pathlib.Path(__file__).parent, text=True, capture_output=True, timeout=30,
                           input="".join((m if isinstance(m, str) else json.dumps(m)) + "\n" for m in messages),
                           env=os.environ | {"JOURNAUX": str(self.dossier), "SERVICES": "web", "SONDE": "echo active"})
        self.assertEqual(r.stderr, "")
        return [json.loads(ligne) for ligne in r.stdout.splitlines()]

    def test_les_memes_outils_en_lecture_seule(self):
        decouverte, liste = self.dire(demande("server/discover"), demande("tools/list"))
        self.assertEqual(decouverte["result"]["supportedVersions"], ["2026-07-28"])
        self.assertEqual([o["name"] for o in liste["result"]["tools"]], ["lister_journaux", "lire_journal", "etat_service"])
        self.assertTrue(all(o["annotations"]["readOnlyHint"] and o["inputSchema"]["additionalProperties"] is False for o in liste["result"]["tools"]))

    def test_les_appels(self):
        r = self.dire(demande("tools/call", name="lister_journaux"), demande("tools/call", name="lire_journal", arguments={"fichier": "web.log", "lignes": 1}),
                      demande("tools/call", name="etat_service", arguments={"service": "web"}))
        self.assertEqual([x["result"]["content"][0]["text"] for x in r], ['["web.log"]', "disque plein", "active web"])
        self.assertFalse(any(x["result"]["isError"] for x in r))

    def test_les_limites_restent(self):
        r = self.dire(*(demande("tools/call", name="lire_journal", arguments={"fichier": f, "lignes": n}) for f, n in (("secret.txt", 1), ("../x.log", 1), ("web.log", 9999))))
        self.assertTrue(all(x["result"]["isError"] for x in r))
        self.assertNotIn("SECRET", json.dumps(r))

    def test_les_erreurs_de_protocole(self):
        r = self.dire("pas du json", "[]", {"jsonrpc": "2.0", "method": "notifications/x"}, demande("tools/list", version="2025-11-25"),
                      demande("prompts/list"), demande("tools/call", name="rm"), {"jsonrpc": "2.0", "id": 9, "method": "tools/list"})
        self.assertEqual([x["error"]["code"] for x in r], [-32700, -32600, -32022, -32601, -32602, -32022])     # La notification ne reçoit rien.


if __name__ == "__main__":
    unittest.main()

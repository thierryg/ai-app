"""Tests du faux serveur LLM : python3 -m unittest discover outils/faux-llm"""
import json
import pathlib
import sys
import threading
import time
import unittest
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from faux_llm import Serveur  # noqa: E402

OUTIL = {"type": "function", "function": {"name": "espace_disque", "parameters": {
    "type": "object", "properties": {"chemin": {"type": "string"}}}}}


class FauxLLM(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        regles = [{"contient": "capitale", "texte": "Paris."}]
        cls.serveur = Serveur(("127.0.0.1", 0), regles)
        cls.base = f"http://127.0.0.1:{cls.serveur.server_port}"
        threading.Thread(target=cls.serveur.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.serveur.shutdown()
        cls.serveur.server_close()

    def appel(self, chemin, corps=None, **entetes):
        donnees = corps if isinstance(corps, bytes) else None if corps is None else json.dumps(corps).encode()
        requete = urllib.request.Request(self.base + chemin, donnees,
                                         {k.replace("_", "-"): v for k, v in entetes.items()})
        try:
            with urllib.request.urlopen(requete, timeout=5) as reponse:
                return reponse.status, reponse.read().decode()
        except urllib.error.HTTPError as erreur:
            with erreur:
                return erreur.code, erreur.read().decode()

    def discuter(self, texte, role="user", entetes=None, **champs):
        corps = {"model": "x", "messages": [{"role": role, "content": texte}], **champs}
        return self.appel("/v1/chat/completions", corps, **(entetes or {}))

    def test_echo_et_determinisme(self):
        premier, second = self.discuter("Bonjour"), self.discuter("Bonjour")
        self.assertEqual(premier, second)
        objet = json.loads(premier[1])
        self.assertEqual(objet["choices"][0]["message"]["content"], "Écho : Bonjour")
        self.assertEqual(objet["usage"], {"prompt_tokens": 1, "completion_tokens": 3, "total_tokens": 4})

    def test_regle_de_scenario(self):
        self.assertIn("Paris.", self.discuter("Quelle est la capitale ?")[1])

    def test_appel_outil_puis_resultat(self):
        objet = json.loads(self.discuter("utilise espace_disque", tools=[OUTIL])[1])
        choix = objet["choices"][0]
        self.assertEqual(choix["finish_reason"], "tool_calls")
        self.assertIsNone(choix["message"]["content"])
        self.assertEqual(json.loads(choix["message"]["tool_calls"][0]["function"]["arguments"]),
                         {"chemin": "exemple"})
        self.assertIn("Résultat de l'outil : 42 Go", self.discuter("42 Go", role="tool", tools=[OUTIL])[1])

    def test_schema_json(self):
        schema = {"type": "object", "$defs": {"n": {"type": "integer", "minimum": 3}},
                  "properties": {"etat": {"enum": ["ok", "ko"]}, "n": {"$ref": "#/$defs/n"},
                                 "liste": {"type": "array", "items": {"type": "boolean"}}}}
        reponse = json.loads(self.discuter("x", response_format={
            "type": "json_schema", "json_schema": {"name": "s", "schema": schema}})[1])
        self.assertEqual(json.loads(reponse["choices"][0]["message"]["content"]),
                         {"etat": "ok", "n": 3, "liste": [True]})

    def blocs(self, texte):
        lignes = [ligne[6:] for ligne in texte.split("\n\n") if ligne]
        return [json.loads(ligne) for ligne in lignes if ligne != "[DONE]"], lignes[-1]

    def test_flux(self):
        blocs, fin = self.blocs(self.discuter("un deux", stream=True, stream_options={"include_usage": True})[1])
        self.assertEqual(fin, "[DONE]")
        self.assertEqual("".join(b["choices"][0]["delta"].get("content", "") for b in blocs if b["choices"]),
                         "Écho : un deux")
        self.assertEqual(blocs[-1]["usage"]["completion_tokens"], 4)

    def test_flux_outil_fragmente(self):
        blocs, _ = self.blocs(self.discuter("espace_disque", tools=[OUTIL], stream=True)[1])
        arguments = "".join(a["function"]["arguments"] for b in blocs
                            for a in b["choices"][0]["delta"].get("tool_calls", []))
        self.assertEqual(json.loads(arguments), {"chemin": "exemple"})

    def test_coupure_du_flux(self):
        self.assertNotIn("[DONE]", self.discuter("un deux trois", stream=True, entetes={"X_Panne": "coupure"})[1])

    def test_pannes(self):
        self.assertEqual(self.discuter("x", entetes={"X_Panne": "500"})[0], 500)
        codes = [self.discuter("x", entetes={"X_Panne": "429x2", "X_Session": "a"})[0] for _ in range(3)]
        self.assertEqual(codes, [429, 429, 200])
        with self.assertRaises(ValueError):
            json.loads(self.discuter("x", entetes={"X_Panne": "json_invalide"})[1])
        debut = time.monotonic()
        self.discuter("x", entetes={"X_Panne": "lent:200"})
        self.assertGreaterEqual(time.monotonic() - debut, 0.2)

    def test_limite_de_jetons(self):
        choix = json.loads(self.discuter("un deux trois", max_tokens=3)[1])["choices"][0]
        self.assertEqual((choix["message"]["content"], choix["finish_reason"]), ("Écho : un", "length"))

    def test_embeddings(self):
        corps = {"model": "x", "input": ["le disque est plein", "le disque est vide", "poème sur la mer"]}
        a, b, c = [d["embedding"] for d in json.loads(self.appel("/v1/embeddings", corps)[1])["data"]]
        def cosinus(u, v):
            return sum(x * y for x, y in zip(u, v))
        self.assertAlmostEqual(cosinus(a, a), 1, places=4)
        self.assertGreater(cosinus(a, b), cosinus(a, c))

    def test_requetes_invalides(self):
        self.assertEqual(self.appel("/v1/chat/completions", b"{")[0], 400)
        self.assertEqual(self.appel("/v1/chat/completions", {"model": "x"})[0], 400)
        self.assertEqual(self.appel("/v1/chat/completions", {"messages": []})[0], 400)
        self.assertEqual(self.appel("/inconnu")[0], 404)

    def test_journal(self):
        self.appel("/_reinitialiser", {})
        self.discuter("trace")
        journal = json.loads(self.appel("/_journal")[1])
        self.assertEqual(journal[0]["corps"]["messages"][0]["content"], "trace")


if __name__ == "__main__":
    unittest.main()

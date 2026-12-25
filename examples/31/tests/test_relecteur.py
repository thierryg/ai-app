"""Le contrat du relecteur, commun aux six langages. SOLUTION=dossier python3 -m unittest"""
import http.server
import json
import os
import pathlib
import subprocess
import tempfile
import threading
import unittest

SOLUTION = pathlib.Path(os.environ.get("SOLUTION", pathlib.Path(__file__).resolve().parents[1] / "solution/python3")).resolve()
REGLES = {"consigne": "Relis.", "schema": {"type": "object"}, "ignorer": ["*.lock", "docs/*", "exact.txt"], "gravite_min": "important", "maximum": 3, "jetons": 300}


def fichier(nom, *lignes, debut=1):
    """Une modification d'un seul morceau. Chaque ligne commence par +, - ou espace."""
    ancien, nouveau = sum(l[0] != "+" for l in lignes), sum(l[0] != "-" for l in lignes)
    return "\n".join([f"diff --git a/{nom} b/{nom}", f"--- a/{nom}", f"+++ b/{nom}", f"@@ -{debut},{ancien} +{debut},{nouveau} @@ def f():", *lignes]) + "\n"


def remarque(ligne=2, citation="return a / b", **plus):
    return {"ligne": ligne, "citation": citation, "probleme": "division par zéro", "scenario": "b = 0 lève une erreur", "gravite": "important"} | plus


SIMPLE = fichier("calcul.py", " def f(a, b):", "-    return a", "+    return a / b", " ")


class Modele(http.server.BaseHTTPRequestHandler):
    def do_POST(self):  # noqa: N802
        self.server.demandes.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.server.cles.append(self.headers.get("Authorization"))
        r = self.server.reponses[min(len(self.server.demandes), len(self.server.reponses)) - 1]
        code = r if isinstance(r, int) else 200
        if isinstance(r, list):
            r = {"finish_reason": "stop", "message": {"role": "assistant", "content": json.dumps({"remarques": r}, ensure_ascii=False)}}
        elif isinstance(r, str):
            r = {"finish_reason": "stop", "message": {"role": "assistant", "content": r}}
        corps = json.dumps({"choices": [r]}).encode() if code == 200 else b"{}"
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


class Relecteur(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run(["make", "-s", "construire"], cwd=SOLUTION, check=True)
        cls.commande = subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, check=True, capture_output=True, text=True).stdout.split()

    def lancer(self, diff, *reponses, env=None, base=None, **regles):
        s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Modele)
        s.reponses, s.demandes, s.cles = reponses or ([],), [], []
        threading.Thread(target=s.serve_forever, daemon=True).start()
        try:
            with tempfile.TemporaryDirectory() as d:
                chemin = pathlib.Path(d, "regles.json")
                chemin.write_text(json.dumps(REGLES | regles, ensure_ascii=False), encoding="utf-8")
                propre = {k: v for k, v in os.environ.items() if k != "LLM_API_KEY"}
                r = subprocess.run(self.commande, cwd=SOLUTION, input=diff if isinstance(diff, bytes) else diff.encode(), capture_output=True, timeout=60,
                                   env=propre | {"REGLES": str(chemin), "LLM_BASE_URL": base or f"http://127.0.0.1:{s.server_address[1]}/v1", "LLM_MODEL": "essai"} | (env or {}))
        finally:
            s.shutdown()
            s.server_close()
        self.demandes, self.cles, self.code, self.erreur = s.demandes, s.cles, r.returncode, r.stderr.decode()
        return json.loads(r.stdout) if r.stdout.strip() else None

    def lignes(self, r):
        return [(x["fichier"], x["ligne"]) for x in r["remarques"]]

    def raisons(self, r):
        return [x["raison"] for x in r["ecartees"]]

    # ---- Le cas simple ----
    def test_une_remarque(self):
        r = self.lancer(SIMPLE, [remarque()])
        self.assertEqual(r, {"verdict": "commenter", "remarques": [{"fichier": "calcul.py", "ligne": 2, "gravite": "important", "probleme": "division par zéro", "scenario": "b = 0 lève une erreur", "source": "modele"}],
                             "ecartees": [], "non_relus": [], "appels": 1})
        self.assertEqual(self.code, 0)

    def test_la_demande(self):
        self.lancer(SIMPLE, [])
        d = self.demandes[0]
        self.assertEqual((d["model"], d["temperature"], d["max_tokens"], d["response_format"]["json_schema"]["schema"]), ("essai", 0, 300, {"type": "object"}))
        self.assertEqual([m["content"] for m in d["messages"]], ["Relis.", "Fichier : calcul.py\n     1| def f(a, b):\n-     |     return a\n+    2|     return a / b\n     3| "])
        self.assertEqual(self.cles, [None])
        self.lancer(SIMPLE, [], env={"LLM_API_KEY": "cle-essai"})
        self.assertEqual(self.cles, ["Bearer cle-essai"])

    def test_rien(self):
        self.assertEqual(self.lancer(SIMPLE, [])["verdict"], "rien")
        self.assertEqual(self.lancer(""), {"verdict": "rien", "remarques": [], "ecartees": [], "non_relus": [], "appels": 0})

    def test_bloquant(self):
        self.assertEqual((self.lancer(SIMPLE, [remarque(gravite="bloquant")])["verdict"], self.code), ("bloquer", 1))

    # ---- Lire une modification ----
    def test_plusieurs_fichiers_et_morceaux(self):
        a = fichier("a.py", " x = 1", "+y = 2") + "@@ -40,2 +41,3 @@\n z = 1\n+t = 9\n u = 1\n"
        r = self.lancer(a + fichier("b/c.py", "+k = 7", debut=5), [remarque(42, "t = 9")], [remarque(5, "k = 7")])
        self.assertEqual((self.lignes(r), r["appels"]), ([("a.py", 42), ("b/c.py", 5)], 2))

    def test_les_compteurs_decident(self):
        """« --- commentaire » est ici une ligne supprimée, qui commençait par « -- ». Et « +++ x » une ligne ajoutée."""
        r = self.lancer(fichier("a.sql", "--- un commentaire", "+++ x", "+select 1") + fichier("b.py", "+k = 7"), [remarque(2, "select 1")], [remarque(1, "k = 7")])
        self.assertEqual(self.lignes(r), [("a.sql", 2), ("b.py", 1)])
        self.assertIn("-     | -- un commentaire\n+    1| ++ x", self.demandes[0]["messages"][1]["content"])

    def test_compteurs_absents_et_fin_sans_saut(self):
        self.assertEqual(self.lignes(self.lancer("--- a/x\n+++ b/x\n@@ -3 +3 @@\n-a\n+b\n\\ No newline at end of file\n", [remarque(3, "b")])), [("x", 3)])

    def test_fichier_supprime(self):
        mort = "diff --git a/m.py b/m.py\n--- a/m.py\n+++ /dev/null\n@@ -1,2 +0,0 @@\n-a = 1\n-b = 2\n"
        self.assertEqual(self.lignes(self.lancer(mort + SIMPLE, [remarque()])), [("calcul.py", 2)])
        self.assertEqual(len(self.demandes), 1)

    def test_nom_avec_date(self):
        self.assertEqual(self.lignes(self.lancer(SIMPLE.replace("+++ b/calcul.py", "+++ b/calcul.py\t2026-12-25"), [remarque()])), [("calcul.py", 2)])

    def test_sans_saut_de_ligne_au_milieu(self):
        """La ligne « \\ No newline… » n'est pas du code : elle peut suivre l'ancienne version, au milieu du morceau."""
        self.assertEqual(self.lignes(self.lancer("--- a/x\n+++ b/x\n@@ -3 +3 @@\n-a\n\\ No newline at end of file\n+b\n", [remarque(3, "b")])), [("x", 3)])

    def test_rien_n_a_change(self):
        self.assertEqual(self.lancer(fichier("a.py", " x = 1"), [])["appels"], 0)

    def test_modification_coupee(self):
        entete = "--- a/x\n+++ b/x\n"
        for texte in (entete + "@@ -1,2 +1 @@\n a\n+b\n-c\n", entete + "@@ -1 +1,2 @@\n a\n-b\n+c\n", SIMPLE.rsplit("\n", 3)[0] + "\n", SIMPLE + fichier("b.py", " a", " b", " c").rsplit("\n", 2)[0], "@@ -1 +1 @@\n-a\n+b\n"):
            with self.subTest(texte[-20:]):
                self.assertIsNone(self.lancer(texte, []))
                self.assertEqual((self.code, len(self.demandes)), (2, 0))
                self.assertTrue(self.erreur.strip())

    def test_ignorer(self):
        r = self.lancer(fichier("uv.lock", "+a") + fichier("docs/guide.md", "+b") + fichier("exact.txt", "+c") + fichier("mes/docs/x.py", "+k = 7"), [])
        self.assertEqual((r["appels"], self.demandes[0]["messages"][1]["content"].splitlines()[0]), (1, "Fichier : mes/docs/x.py"))

    # ---- Une remarque se mérite ----
    def test_la_citation_corrige_le_numero(self):
        self.assertEqual(self.lignes(self.lancer(SIMPLE, [remarque(17)])), [("calcul.py", 2)])

    def test_ecartees(self):
        # Le numéro « true » vaut 1 en Python : il ne doit pas passer.
        r = self.lancer(fichier("a.py", " x = 1", "+y = 2", "+y = 2", "-w = 4"), [
            remarque(2, "z = 3"), remarque(9, "y = 2"), remarque(2, "y = 2", scenario="  "), remarque(2, "y = 2", gravite="grave"), remarque(2, "y = 2", gravite="mineur"),
            remarque("2", "y = 2"), remarque(True, "y = 2"), "bravo", remarque(4, "w = 4"), remarque(2, " "), {"ligne": 2}])
        self.assertEqual(self.raisons(r), ["citation introuvable", "citation ambiguë", "sans scénario", "mal formée", "sous le seuil", "mal formée", "mal formée", "mal formée", "citation introuvable", "citation introuvable", "mal formée"])
        self.assertEqual([x["ligne"] for x in r["ecartees"]], [2, 9, 2, 2, 2, 0, 0, 0, 4, 2, 2])
        self.assertEqual((r["verdict"], self.code), ("rien", 0))

    def test_une_citation_en_double_mais_bien_placee(self):
        self.assertEqual(self.lignes(self.lancer(fichier("a.py", "+y = 2", "+y = 2"), [remarque(2, "y = 2")])), [("a.py", 2)])

    def test_une_ligne_voisine_compte(self):
        """Retirer un contrôle casse la ligne d'après, qui n'a pas changé."""
        self.assertEqual(self.lignes(self.lancer(fichier("a.py", "-if b == 0: return", " return a / b"), [remarque(1)])), [("a.py", 1)])

    def test_seuil(self):
        self.assertEqual(self.lancer(SIMPLE, [remarque(gravite="mineur")], gravite_min="mineur")["verdict"], "commenter")
        self.assertEqual(self.raisons(self.lancer(SIMPLE, [remarque()], gravite_min="bloquant")), ["sous le seuil"])

    def test_ordre_doublons_maximum(self):
        d = fichier("b.py", *[f"+v{i} = {i}" for i in range(1, 7)])
        r = self.lancer(d + fichier("a.py", "+w = 1"), [remarque(5, "v5 = 5"), remarque(2, "v2 = 2", probleme="premier"), remarque(2, "v2 = 2", probleme="second"), remarque(3, "v3 = 3"), remarque(4, "v4 = 4", gravite="bloquant")], [remarque(1, "w = 1")])
        self.assertEqual(self.lignes(r), [("b.py", 4), ("a.py", 1), ("b.py", 2)])
        self.assertEqual((r["remarques"][2]["probleme"], [(x["ligne"], x["raison"]) for x in r["ecartees"]]), ("premier", [(2, "doublon"), (3, "au-delà du maximum"), (5, "au-delà du maximum")]))

    def test_un_doublon_garde_le_plus_grave(self):
        r = self.lancer(SIMPLE, [remarque(probleme="petit"), remarque(probleme="grand", gravite="bloquant")])
        self.assertEqual(([x["probleme"] for x in r["remarques"]], self.raisons(r)), (["grand"], ["doublon"]))

    def test_la_meme_ligne_dans_deux_fichiers(self):
        r = self.lancer(fichier("a.py", "+k = 7") + fichier("b.py", "+k = 7"), [remarque(1, "k = 7")])
        self.assertEqual((self.lignes(r), r["ecartees"]), ([("a.py", 1), ("b.py", 1)], []))

    def test_un_bloquant_n_est_jamais_cache(self):
        r = self.lancer(fichier("b.py", *[f"+v{i} = {i}" for i in range(1, 6)]), [remarque(i, f"v{i} = {i}", gravite="bloquant") for i in range(1, 6)])
        self.assertEqual(len(r["remarques"]), 5)

    # ---- Le serveur ne répond pas toujours ----
    def test_un_second_essai(self):
        for code in (429, 503):
            r = self.lancer(SIMPLE, code, [remarque()])
            self.assertEqual((r["verdict"], r["appels"]), ("commenter", 2))

    def test_ne_jamais_dire_rien_quand_on_n_a_pas_lu(self):
        coupee = {"finish_reason": "length", "message": {"role": "assistant", "content": '{"remarques": []}'}}
        for reponse, raison, appels in ((500, "HTTP 500", 2), (400, "HTTP 400", 1), ("bonjour", "réponse illisible", 1), ('{"remarques": 3}', "réponse illisible", 1), ("[]", "réponse illisible", 1), (coupee, "réponse coupée", 1)):
            with self.subTest(raison):
                r = self.lancer(SIMPLE, reponse)
                self.assertEqual((r["verdict"], r["non_relus"], r["appels"], self.code), ("incomplet", [{"fichier": "calcul.py", "raison": raison}], appels, 1))
        r = self.lancer(SIMPLE, base="http://127.0.0.1:9/v1")
        self.assertEqual((r["non_relus"][0]["raison"], r["appels"]), ("serveur injoignable", 2))

    def test_un_fichier_perdu_n_arrete_pas_les_autres(self):
        r = self.lancer(SIMPLE + fichier("b.py", "+k = 7"), 400, [remarque(1, "k = 7")])
        self.assertEqual((r["verdict"], self.lignes(r), self.code), ("incomplet", [("b.py", 1)], 1))
        r = self.lancer(SIMPLE + fichier("b.py", "+k = 7"), 400, [remarque(1, "k = 7", gravite="bloquant")])
        self.assertEqual((r["verdict"], len(r["non_relus"])), ("bloquer", 1))

    # ---- Les secrets ----
    def test_un_secret_est_vu_et_ne_part_pas(self):
        r = self.lancer(fichier("conf.py", "+API_KEY = 'abcd1234efgh'", '+Token: "é1234567"', " vieux_secret = 'encore-la-dedans'", "+secret = 'abcdefgh', token = 'court'"), [])
        self.assertEqual((r["verdict"], self.lignes(r)), ("bloquer", [("conf.py", 1), ("conf.py", 2), ("conf.py", 4)]))
        self.assertEqual(r["remarques"][0], {"fichier": "conf.py", "ligne": 1, "gravite": "bloquant", "probleme": "secret écrit dans le code", "scenario": "quiconque lit le dépôt peut s'en servir", "source": "regle"})
        self.assertEqual(self.demandes[0]["messages"][1]["content"].splitlines()[1:], ["+    1| API_KEY = '***'", '+    2| Token: "***"', "     3| vieux_secret = '***'", "+    4| secret = '***', token = 'court'"])

    def test_ce_qui_n_est_pas_un_secret(self):
        r = self.lancer(fichier("a.py", '+token = os.environ["TOKEN_API"]', '+token = "court"', '+if token == "abcdefghijkl":', "+secret", '+nom = "abcdefghijkl"', '+password = "abcdefghijk'), [])
        self.assertEqual(r["remarques"], [])

    def test_accents(self):
        r = self.lancer(fichier("été.py", "+prix = « 3 € »"), [remarque(1, "« 3 € »", probleme="œuf")])
        self.assertEqual((self.lignes(r), r["remarques"][0]["probleme"]), ([("été.py", 1)], "œuf"))

    def test_un_vieux_fichier(self):
        """Un octet qui n'est pas de l'UTF-8 ne doit ni arrêter la lecture, ni casser la demande."""
        r = self.lancer(fichier("vieux.c", "+cafe = 1; // café").encode("latin-1"), [remarque(1, "cafe = 1;")])
        self.assertEqual((self.lignes(r), r["appels"]), ([("vieux.c", 1)], 1))
        self.assertIn("// caf\ufffd", self.demandes[0]["messages"][1]["content"])

    def test_une_majuscule_turque(self):
        r = self.lancer(fichier("a.py", "+İİİ_token = 'abcdefgh'"), [])
        self.assertEqual(self.demandes[0]["messages"][1]["content"].splitlines()[1], "+    1| İİİ_token = '***'")


if __name__ == "__main__":
    unittest.main()

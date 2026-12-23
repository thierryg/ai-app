"""Contrat commun de la gateway. SOLUTION désigne le dossier de l'implémentation."""
import concurrent.futures
import hashlib
import http.client
import http.server
import json
import os
import shlex
import subprocess
import tempfile
import threading
import time
import unittest

SOLUTION = os.environ["SOLUTION"]
COMMANDE = shlex.split(subprocess.run(["make", "-s", "commande"], cwd=SOLUTION, text=True,
                                      capture_output=True, check=True).stdout)
SECRET = "SECRET-DU-PROMPT"


class Fournisseur:
    """Un faux fournisseur. « panne » : code HTTP, « lent », « illisible », « coupure » ou None."""

    def __init__(self, panne=None):
        self.panne, self.recus, self.cles, self.usage, self.duree = panne, [], [], (1000, 400, 50), 0
        moi = self

        class Gestionnaire(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                corps = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                moi.recus.append(corps)
                moi.cles.append(self.headers.get("Authorization"))
                time.sleep(3 if moi.panne == "lent" else moi.duree)
                try:
                    self.repondre(corps)
                except OSError:
                    pass

            def repondre(self, corps):
                usage = moi.usage and {"prompt_tokens": moi.usage[0], "completion_tokens": moi.usage[2],
                                       "prompt_tokens_details": {"cached_tokens": moi.usage[1]}}
                if isinstance(moi.panne, int):
                    return self.envoyer(moi.panne, b'{"error": {"message": "detail du fournisseur"}}')
                if moi.panne == "illisible":
                    return self.envoyer(200, b'{"choices": [')
                if not corps.get("stream"):
                    return self.envoyer(200, json.dumps({"choices": [{"message": {"content": "ok"}}], "usage": usage}).encode())
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream")
                self.end_headers()
                for mot in ("un", "deux"):
                    self.wfile.write(f'data: {{"choices": [{{"delta": {{"content": "{mot}"}}}}]}}\n\n'.encode())
                    self.wfile.flush()
                    time.sleep(0.3)
                if moi.panne != "coupure":
                    if usage and (corps.get("stream_options") or {}).get("include_usage"):
                        self.wfile.write(f'data: {json.dumps({"choices": [], "usage": usage})}\n\n'.encode())
                    self.wfile.write(b"data: [DONE]\n\n")

            def envoyer(self, code, contenu):
                self.send_response(code)
                self.send_header("Content-Length", str(len(contenu)))
                self.end_headers()
                self.wfile.write(contenu)

            def log_message(self, *_):
                pass

        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Gestionnaire)
        self.http.daemon_threads = True
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.http.server_port}/v1"

    def fermer(self):
        self.http.shutdown()
        self.http.server_close()


class Gateway(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c = Fournisseur(), Fournisseur(), Fournisseur()
        self.sorties = tempfile.TemporaryFile("w+")

    def tearDown(self):
        if getattr(self, "processus", None):
            self.processus.kill()
            self.processus.wait()
        for f in (self.a, self.b, self.c):
            f.fermer()
        self.sorties.close()

    def demarrer(self, budget=1.0, par_minute=1000, echecs_max=100, repos_ms=600, **autres):
        def cible(nom, f, entree, cache, sortie):
            return {"nom": nom, "url": f.url, "modele": f"modele-{nom}", "cle_env": f"CLE_{nom.upper()}",
                    "entree": entree, "cache": cache, "sortie": sortie, "delai_ms": 700}
        equipe = {"budget_jour": budget, "requetes_minute": par_minute, "modeles": ["standard", "auto"]}
        config = {
            "equipes": {nom: {**equipe, "cle_sha256": hashlib.sha256(f"cle-{nom}".encode()).hexdigest()} for nom in ("rouge", "bleu")},
            "modeles": {"standard": [cible("a", self.a, 2.0, 0.1, 10.0), cible("b", self.b, 4.0, 0.2, 20.0)],
                        "econome": [cible("c", self.c, 0.1, 0.01, 0.5)]},
            "routage": {"auto": {"simple": "econome", "difficile": "standard", "longueur": 100, "mots": ["pourquoi", "démontre"]}},
            "sortie_max": 200, "echecs_max": echecs_max, "repos_ms": repos_ms, **autres}
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        chemin = os.path.join(dossier.name, "config.json")
        with open(chemin, "w", encoding="utf-8") as fichier:
            json.dump(config, fichier, ensure_ascii=False)
        prise = http.server.HTTPServer(("127.0.0.1", 0), None)      # Un port libre, rendu aussitôt.
        self.port = prise.server_port
        prise.server_close()
        env = {**os.environ, "PORT": str(self.port), "CLE_A": "cle-fournisseur-a", "CLE_B": "cle-fournisseur-b", "CLE_C": ""}
        self.processus = subprocess.Popen([*COMMANDE, chemin], cwd=SOLUTION, env=env, stdout=self.sorties, stderr=self.sorties)
        for _ in range(200):
            try:
                if self.appeler("GET", "/sante")[0] == 200:
                    return
            except OSError:
                time.sleep(0.05)
        self.fail("la gateway n'a pas démarré")

    def appeler(self, methode, chemin, corps=None, cle="cle-rouge"):
        lien = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            entetes = {"Authorization": f"Bearer {cle}"} if cle else {}
            lien.request(methode, chemin, corps if isinstance(corps, (bytes, type(None))) else json.dumps(corps).encode(), entetes)
            reponse = lien.getresponse()
            return reponse.status, dict((k.lower(), v) for k, v in reponse.getheaders()), reponse.read()
        finally:
            lien.close()

    def demander(self, texte="Bonjour", cle="cle-rouge", modele="standard", **options):
        return self.appeler("POST", "/v1/chat/completions",
                            {"model": modele, "messages": [{"role": "user", "content": texte}], **options}, cle)

    def couts(self, cle="cle-rouge"):
        return json.loads(self.appeler("GET", "/couts", cle=cle)[2])

    def genre(self, reponse):
        return json.loads(reponse[2])["error"]["type"]

    # Un appel ordinaire

    def test_appel_simple(self):
        self.demarrer()
        code, entetes, corps = self.demander(temperature=0.5)
        self.assertEqual((code, json.loads(corps)["choices"][0]["message"]["content"]), (200, "ok"))
        self.assertEqual((entetes["x-fournisseur"], entetes["x-tentatives"]), ("a", "1"))
        self.assertEqual((self.a.recus[0]["model"], self.a.recus[0]["temperature"]), ("modele-a", 0.5))
        self.assertEqual(self.a.cles, ["Bearer cle-fournisseur-a"])

    def test_cout_exact(self):
        """600 jetons à 2 $, 400 en cache à 0,10 $, 50 écrits à 10 $ : 1 740 000 nanodollars."""
        self.demarrer()
        self.assertEqual(self.demander()[1]["x-cout"], "1740000")
        self.demander()
        self.assertEqual(self.couts(), {"equipe": "rouge", "budget": 10**9, "depense": 3480000, "reserve": 0, "requetes": 2,
                                        "entree": 2000, "cache": 800, "sortie": 100})
        self.assertEqual(self.couts("cle-bleu")["depense"], 0)

    def test_compteurs_absents(self):
        """Sans compteur, la réservation est facturée. Une dépense inconnue n'est pas une dépense nulle."""
        self.demarrer()
        self.a.usage = None
        self.assertEqual(self.demander()[0], 200)
        self.assertGreater(self.couts()["depense"], 200 * 20000)

    # Qui a le droit

    def test_cles(self):
        self.demarrer()
        for cle in (None, "", "autre", "cle-roug"):
            self.assertEqual(self.demander(cle=cle)[0], 401)
        self.assertEqual(self.appeler("GET", "/couts", cle="autre")[0], 401)
        self.assertEqual(self.a.recus, [])

    def test_modele_non_autorise(self):
        self.demarrer()
        for modele in ("econome", "modele-a", "inconnu", None, ["standard"]):
            self.assertEqual(self.demander(modele=modele)[0], 403, modele)

    def test_requetes_illisibles(self):
        self.demarrer()
        for corps in (b"", b"{", b"[]", b"null", b'{"model": "standard"}', b'{"model": "standard", "messages": []}',
                      b'{"model": "standard", "messages": "x"}', b'{"model": "standard", "messages": [1]}'):
            self.assertEqual(self.appeler("POST", "/v1/chat/completions", corps)[0], 400, corps)
        self.assertEqual(self.appeler("POST", "/v1/chat/completions", b" " * (1024 * 1024 + 1))[0], 413)
        self.assertEqual(self.appeler("POST", "/v1/autre", b"{}")[0], 404)
        self.assertEqual(self.demander()[0], 200)

    # Borner la dépense

    def test_sortie_bornee(self):
        self.demarrer()
        self.demander()
        self.demander(max_tokens=20)
        self.demander(max_tokens=100000)
        self.demander(max_completion_tokens=30)
        self.assertEqual([r["max_tokens"] for r in self.a.recus], [200, 20, 200, 30])
        self.assertNotIn("max_completion_tokens", self.a.recus[3])

    def test_contournements(self):
        self.demarrer()
        for options in ({"n": 50}, {"max_tokens": -5}, {"max_tokens": "beaucoup"}, {"max_tokens": 1.5}):
            self.assertEqual(self.demander(**options)[0], 400, options)
        self.assertEqual(self.a.recus, [])

    def test_budget(self):
        self.demarrer(budget=0.006)
        self.assertEqual(self.demander()[0], 200)              # Réserve environ 4,3 millions de nanodollars.
        refus = self.demander()
        self.assertEqual((refus[0], self.genre(refus)), (402, "budget"))
        self.assertEqual(self.demander(cle="cle-bleu")[0], 200)
        self.assertEqual(self.couts()["reserve"], 0)

    def test_budget_en_parallele(self):
        """Dix requêtes au même instant, un budget pour deux. Sans réservation, les dix passeraient."""
        self.demarrer(budget=0.01)
        self.a.duree = 0.4
        with concurrent.futures.ThreadPoolExecutor(10) as groupe:
            codes = [r[0] for r in groupe.map(lambda _: self.demander(), range(10))]
        self.assertEqual((codes.count(200), codes.count(402)), (2, 8))
        self.assertEqual(len(self.a.recus), 2)
        self.assertEqual(self.couts()["reserve"], 0)

    def test_quota(self):
        self.demarrer(par_minute=3)
        reponses = [self.demander() for _ in range(4)]
        self.assertEqual([r[0] for r in reponses], [200, 200, 200, 429])
        self.assertTrue(1 <= int(reponses[3][1]["retry-after"]) <= 60)
        self.assertEqual(self.demander(cle="cle-bleu")[0], 200)

    # Le repli

    def test_pannes_invisibles(self):
        self.demarrer()
        for panne in (500, 503, 429, 401, "lent", "illisible"):
            self.a.panne = panne
            code, entetes, _ = self.demander()
            self.assertEqual((code, entetes["x-fournisseur"], entetes["x-tentatives"]), (200, "b", "2"), panne)
        self.assertEqual(self.b.recus[0]["model"], "modele-b")
        self.assertEqual(self.couts()["depense"], 6 * 3480000)  # Au prix du secours.

    def test_fournisseur_absent(self):
        self.demarrer()
        self.a.fermer()
        self.assertEqual(self.demander()[1]["x-fournisseur"], "b")

    def test_requete_fautive(self):
        """Un 400 serait un 400 partout : pas de repli, pas de dépense."""
        self.demarrer()
        self.a.panne = 400
        code, _, corps = self.demander()
        self.assertEqual((code, b"detail du fournisseur" in corps, len(self.b.recus)), (400, True, 0))
        self.assertEqual(self.couts()["depense"], 0)

    def test_tout_en_panne(self):
        self.demarrer()
        self.a.panne = self.b.panne = 500
        reponse = self.demander()
        self.assertEqual((reponse[0], self.genre(reponse)), (502, "fournisseurs"))
        self.assertNotIn(b"detail", reponse[2])
        self.assertEqual((self.couts()["depense"], self.couts()["reserve"]), (0, 0))

    def test_repos(self):
        self.demarrer(echecs_max=2)
        self.a.panne = 500
        tentatives = [self.demander()[1]["x-tentatives"] for _ in range(4)]
        self.assertEqual((tentatives, len(self.a.recus)), (["2", "2", "1", "1"], 2))
        self.a.panne = None
        time.sleep(0.8)
        self.assertEqual(self.demander()[1]["x-fournisseur"], "a")

    def test_tout_au_repos(self):
        self.demarrer(echecs_max=1, repos_ms=5000)
        self.a.panne = self.b.panne = 500
        self.assertEqual(self.demander()[0], 502)
        code, entetes, _ = self.demander()
        self.assertEqual((code, "retry-after" in entetes, len(self.a.recus)), (503, True, 1))

    # Le flux

    def test_flux(self):
        self.demarrer()
        lien = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        self.addCleanup(lien.close)
        debut = time.monotonic()
        lien.request("POST", "/v1/chat/completions", json.dumps({"model": "standard", "stream": True, "messages": [
            {"role": "user", "content": "Bonjour"}]}), {"Authorization": "Bearer cle-rouge"})
        reponse = lien.getresponse()
        premiere = reponse.readline()
        self.assertLess(time.monotonic() - debut, 0.45)         # Le premier mot n'attend pas le dernier.
        reste = reponse.read()
        self.assertIn(b"un", premiere)
        self.assertTrue(reste.rstrip().endswith(b"data: [DONE]"))
        time.sleep(0.1)
        self.assertEqual(self.couts()["depense"], 1740000)

    def test_flux_coupe(self):
        self.demarrer()
        self.a.panne = "coupure"
        code, _, corps = self.demander(stream=True)
        self.assertEqual((code, b"deux" in corps, b"[DONE]" in corps, len(self.b.recus)), (200, True, False, 0))
        time.sleep(0.1)
        self.assertGreater(self.couts()["depense"], 4000000)

    def test_flux_repli(self):
        self.demarrer()
        self.a.panne = 500
        code, entetes, corps = self.demander(stream=True)
        self.assertEqual((code, entetes["x-fournisseur"], b"[DONE]" in corps), (200, "b", True))

    # Le routage et le journal

    def test_routage(self):
        self.demarrer()
        for texte, attendu in (("Bonjour", "c"), ("Pourquoi le ciel est bleu ?", "a"), ("DÉMONTRE ce théorème", "a"),
                               ("é" * 100, "c"), ("é" * 101, "a")):
            self.assertEqual(self.demander(texte, modele="auto")[1]["x-fournisseur"], attendu, texte)

    def test_journal(self):
        self.demarrer()
        self.demander(SECRET)
        self.demander(SECRET, cle="mauvaise-cle")
        time.sleep(0.1)
        self.sorties.seek(0)
        texte = self.sorties.read()
        for interdit in (SECRET, "cle-rouge", "mauvaise-cle", "cle-fournisseur"):
            self.assertNotIn(interdit, texte)
        lignes = [json.loads(ligne) for ligne in texte.splitlines() if ligne.startswith("{")]
        self.assertEqual({cle: lignes[0][cle] for cle in ("equipe", "cible", "statut", "tentatives", "entree", "cache", "sortie", "cout")},
                         {"equipe": "rouge", "cible": "a", "statut": 200, "tentatives": 1, "entree": 1000, "cache": 400, "sortie": 50, "cout": 1740000})
        self.assertEqual((lignes[1]["statut"], lignes[1]["equipe"]), (401, None))


if __name__ == "__main__":
    unittest.main()

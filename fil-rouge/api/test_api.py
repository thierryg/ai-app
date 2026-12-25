"""Tests de l'API. Avec API_URL, ils visent un service déjà démarré ; sinon, un service en mémoire."""
import http.client
import http.server
import json
import os
import pathlib
import sys
import threading
import unittest
import urllib.error
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from assistant import adaptateurs, domaine, web  # noqa: E402


class ModeleCompteur:
    def __init__(self, panne=False, attente=None):
        self.appels, self.panne, self.attente = 0, panne, attente

    def completer(self, question):
        self.appels += 1
        if self.attente:
            self.attente.wait(5)
        if self.panne:
            raise domaine.ModeleIndisponible("arrêt")
        return f"Réponse à {question}"

    def diffuser(self, question):
        self.appels += 1
        yield "Réponse "
        if self.attente:
            self.attente.wait(5)
        if self.panne:
            raise domaine.ModeleIndisponible("arrêt")
        yield f"à {question}"


class Domaine(unittest.TestCase):
    """Aucun réseau, aucune base : quelques millisecondes."""

    def setUp(self):
        self.modele = ModeleCompteur()
        self.assistant = domaine.Assistant(self.modele, adaptateurs.DepotMemoire())

    def test_une_seule_reponse_par_cle(self):
        premier, nouveau = self.assistant.demander("cle-0001", "Q ?")
        second, encore = self.assistant.demander("cle-0001", " Q ? ")
        self.assertEqual((premier, nouveau, encore, self.modele.appels), (second, True, False, 1))

    def test_refus(self):
        self.assistant.demander("cle-0001", "Q ?")
        with self.assertRaises(domaine.CleReutilisee):
            self.assistant.demander("cle-0001", "Autre ?")
        for question in ("  ", "x" * 2001):
            with self.assertRaises(domaine.QuestionInvalide):
                self.assistant.demander("cle-0002", question)

    def test_panne_puis_reprise_avec_la_meme_cle(self):
        self.modele.panne = True
        with self.assertRaises(domaine.ModeleIndisponible):
            self.assistant.demander("cle-0001", "Q ?")
        self.modele.panne = False
        self.assertTrue(self.assistant.demander("cle-0001", "Q ?")[1])

    def test_demande_simultanee(self):
        self.modele.attente = threading.Event()
        with ThreadPoolExecutor() as groupe:
            premier = groupe.submit(self.assistant.demander, "cle-0001", "Q ?")
            while not self.modele.appels:
                pass
            with self.assertRaises(domaine.DemandeEnCours):
                self.assistant.demander("cle-0001", "Q ?")
            self.modele.attente.set()
            self.assertTrue(premier.result()[1])


class Flux(unittest.TestCase):
    """Le domaine en flux, puis le même flux vu à travers HTTP."""

    def setUp(self):
        self.modele = ModeleCompteur()
        self.depot = adaptateurs.DepotMemoire()
        self.assistant = domaine.Assistant(self.modele, self.depot)

    def servir(self):
        serveur = web.creer(self.assistant)
        threading.Thread(target=serveur.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)
        connexion = http.client.HTTPConnection("127.0.0.1", serveur.server_port, timeout=5)
        self.addCleanup(connexion.close)
        connexion.request("POST", "/v1/questions", json.dumps({"question": "Q ?"}).encode(),
                          {"Idempotency-Key": "cle-0001", "Accept": "text/event-stream"})
        return connexion.getresponse()

    def test_vivant_mais_pas_pret(self):
        """La base tombe : on ne redémarre pas l'API, on cesse de lui envoyer du travail."""
        serveur = web.creer(self.assistant)
        threading.Thread(target=serveur.serve_forever, args=(0.02,), daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)

        def code(chemin):
            c = http.client.HTTPConnection("127.0.0.1", serveur.server_port, timeout=5)
            c.request("GET", chemin)
            try:
                return c.getresponse().status
            finally:
                c.close()
        self.assertEqual((code("/sante"), code("/pret")), (200, 200))
        with urllib.request.urlopen(f"http://127.0.0.1:{serveur.server_port}/sante", timeout=5) as r:
            self.assertEqual(r.headers["X-Version"], "dev")

        def en_panne(_):
            raise OSError("base absente")
        self.depot.lire = en_panne
        self.assertEqual((code("/sante"), code("/pret")), (200, 503))

    def test_le_flux_complet_est_enregistre_puis_rejoue(self):
        self.assertEqual(list(self.assistant.demander_en_flux("cle-0001", "Q ?")), ["Réponse ", "à Q ?"])
        self.assertEqual(list(self.assistant.demander_en_flux("cle-0001", "Q ?")), ["Réponse à Q ?"])
        self.assertEqual(self.modele.appels, 1)

    def test_un_lecteur_parti_libere_la_cle(self):
        flux = self.assistant.demander_en_flux("cle-0001", "Q ?")
        next(flux)
        self.assertIsNone(self.depot.lire("cle-0001").reponse)
        flux.close()
        self.assertIsNone(self.depot.lire("cle-0001"))

    def test_evenements(self):
        reponse = self.servir()
        self.assertEqual(reponse.getheader("Content-Type"), "text/event-stream; charset=utf-8")
        blocs = [b.split("\n") for b in reponse.read().decode().strip().split("\n\n")]
        self.assertEqual([b[0] for b in blocs], ["event: texte", "event: texte", "event: fin"])
        self.assertEqual(json.loads(blocs[-1][1][6:])["reponse"], "Réponse à Q ?")

    def test_panne_au_milieu(self):
        self.modele.panne = True
        self.assertIn("event: erreur", self.servir().read().decode())
        self.assertIsNone(self.depot.lire("cle-0001"))

    def test_refus_avant_le_premier_octet(self):
        self.depot.reserver("cle-0001", "Q ?")
        self.assertEqual(self.servir().status, 409)


class AdaptateurEnFlux(unittest.TestCase):
    """L'adaptateur face à un fournisseur simulé, sain puis coupé."""

    def lire(self, octets):
        class Fournisseur(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"]))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(octets)

            def log_message(self, *_):
                pass
        serveur = http.server.HTTPServer(("127.0.0.1", 0), Fournisseur)
        threading.Thread(target=serveur.handle_request, daemon=True).start()
        self.addCleanup(serveur.server_close)
        return list(adaptateurs.ModeleHttp(f"http://127.0.0.1:{serveur.server_port}", "m").diffuser("Q ?"))

    def test_flux_sain_puis_coupe(self):
        bloc = 'data: {"choices":[{"delta":{"content":"été"}}]}\n\n'.encode()
        self.assertEqual(self.lire(bloc + b"data: [DONE]\n\n"), ["été"])
        for octets in (bloc, b"data: [DONE]\n\n", bloc + b'data: {"error":{"message":"x"}}\n\n'):
            with self.assertRaises(domaine.ModeleIndisponible):
                self.lire(octets)


class Http(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = os.environ.get("API_URL")
        if not cls.base:
            serveur = web.creer(domaine.Assistant(ModeleCompteur(), adaptateurs.DepotMemoire()))
            threading.Thread(target=serveur.serve_forever, daemon=True).start()
            cls.addClassCleanup(serveur.server_close)
            cls.addClassCleanup(serveur.shutdown)
            cls.base = f"http://127.0.0.1:{serveur.server_port}"

    def appeler(self, chemin, corps=None, cle=None):
        donnees = corps if corps is None or isinstance(corps, bytes) else json.dumps(corps).encode()
        requete = urllib.request.Request(self.base + chemin, donnees, {"Idempotency-Key": cle} if cle else {})
        try:
            reponse = urllib.request.urlopen(requete, timeout=10)
        except urllib.error.HTTPError as erreur:
            reponse = erreur
        with reponse:
            return reponse.status, json.load(reponse), reponse.headers

    def test_creation_relecture_repetition(self):
        cle = uuid.uuid4().hex
        code, cree, entetes = self.appeler("/v1/questions", {"question": "Où est /etc ?"}, cle)
        self.assertEqual((code, cree["etat"], entetes["Location"]), (201, "terminee", f"/v1/questions/{cle}"))
        self.assertEqual(self.appeler("/v1/questions", {"question": "Où est /etc ?"}, cle)[:2], (200, cree))
        self.assertEqual(self.appeler(f"/v1/questions/{cle}")[:2], (200, cree))

    def test_erreurs(self):
        cle = uuid.uuid4().hex
        self.appeler("/v1/questions", {"question": "a"}, cle)
        for attendu, corps, c in ((400, {"question": "a"}, None), (400, {"question": "a"}, "x y"), (400, b"{", cle),
                                  (400, {"question": 3}, cle), (422, {"question": "b"}, cle),
                                  (422, {"question": " "}, uuid.uuid4().hex), (413, b"x" * 20001, cle)):
            with self.subTest(attendu=attendu, corps=corps[:20] if isinstance(corps, bytes) else corps):
                code, probleme, entetes = self.appeler("/v1/questions", corps, c)
                self.assertEqual((code, probleme["status"]), (attendu, attendu))
                self.assertEqual(entetes["Content-Type"], "application/problem+json")
        self.assertEqual(self.appeler("/v1/questions/inconnue-0")[0], 404)

    def test_vingt_demandes_simultanees_une_seule_creation(self):
        cle = uuid.uuid4().hex
        with ThreadPoolExecutor(20) as groupe:
            codes = list(groupe.map(lambda _: self.appeler("/v1/questions", {"question": "a"}, cle)[0], range(20)))
        self.assertEqual(codes.count(201), 1, codes)
        self.assertLessEqual(set(codes), {200, 201, 409})


if __name__ == "__main__":
    unittest.main()

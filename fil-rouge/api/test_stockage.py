"""La base tombe : l'utilisateur doit recevoir une réponse claire, pas une connexion coupée. Défaut trouvé par la recette du chapitre 33."""
import json
import threading
import unittest
import urllib.error
import urllib.request

from assistant import adaptateurs, domaine, web


class EnPanne:
    def refuser(self, *_):
        raise domaine.StockageIndisponible("la base ne répond pas")
    reserver = terminer = liberer = lire = refuser


class Modele:
    def completer(self, question):
        return "Bonjour."

    def diffuser(self, question):
        yield "Bonjour."


class Stockage(unittest.TestCase):
    def setUp(self):
        self.serveur = web.creer(domaine.Assistant(Modele(), EnPanne()))
        threading.Thread(target=self.serveur.serve_forever, daemon=True).start()
        self.addCleanup(self.serveur.server_close)
        self.addCleanup(self.serveur.shutdown)

    def appeler(self, chemin, corps=None, **entetes):
        r = urllib.request.Request(f"http://127.0.0.1:{self.serveur.server_port}{chemin}", corps and json.dumps(corps).encode(), entetes)
        with self.assertRaises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(r, timeout=5)
        with e.exception as reponse:
            return reponse.code, json.load(reponse)["title"], reponse.headers["Retry-After"]

    def test_question(self):
        self.assertEqual(self.appeler("/v1/questions", {"question": "Bonjour ?"}, **{"Idempotency-Key": "cle-12345"}), (503, "stockage-indisponible", "1"))

    def test_au_fil_de_l_eau(self):
        self.assertEqual(self.appeler("/v1/questions", {"question": "Bonjour ?"}, Accept="text/event-stream", **{"Idempotency-Key": "cle-12345"}),
                         (503, "stockage-indisponible", "1"))

    def test_lecture(self):
        self.assertEqual(self.appeler("/v1/questions/cle-12345"), (503, "stockage-indisponible", "1"))

    def test_couper_reveille_celui_qui_attend(self):
        import socket
        ici, labas = socket.socketpair()
        with ici, labas:
            ici.settimeout(5)
            threading.Timer(0.05, adaptateurs.couper, [ici]).start()
            self.assertEqual(ici.recv(1), b"")                  # « labas » n'a jamais rien dit, comme une base gelée.


if __name__ == "__main__":
    unittest.main()

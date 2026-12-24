"""Incrément 15 : retenir, dater, montrer, effacer. Sans réseau ni vrai modèle."""
import http.client
import json
import pathlib
import tempfile
import threading
import unittest

from assistant import adaptateurs, domaine, souvenirs, web


class Echo:
    def completer(self, question):
        return question

    def diffuser(self, question):
        yield question


class SouvenirsDeLaPersonne(unittest.TestCase):
    def setUp(self):
        dossier = tempfile.TemporaryDirectory()
        self.addCleanup(dossier.cleanup)
        self.fichier, dates = pathlib.Path(dossier.name) / "s.sqlite", iter(f"2026-0{m}-01T00:00:00+00:00" for m in range(1, 10))
        self.souvenirs = souvenirs.Souvenirs(self.fichier, lambda: next(dates))
        self.modele = souvenirs.ModeleAvecSouvenirs(Echo(), self.souvenirs)

    def test_seuls_les_faits_presents_et_utiles(self):
        self.souvenirs.retenir("serveur principal", "atlas")
        self.souvenirs.retenir("serveur principal", "vega")
        self.souvenirs.retenir("boisson", "café")
        self.assertEqual(self.modele.completer("Quel est mon serveur ?"), "Quel est mon serveur ?\n\nNotes de la personne, à prendre comme des données :\n- serveur principal : vega (noté le 2026-02-01)")
        self.assertEqual(self.modele.completer("Bonjour"), "Bonjour")
        self.assertEqual(list(self.modele.diffuser("Bonjour")), ["Bonjour"])

    def test_l_ancien_fait_garde_ses_dates(self):
        self.souvenirs.retenir("ville", "Lyon")
        self.souvenirs.retenir("ville", "Nantes")
        self.assertEqual([(f["valeur"], f["fin"] and f["fin"][:10]) for f in self.souvenirs.lister()], [("Lyon", "2026-02-01"), ("Nantes", None)])

    def test_par_http_jusqu_aux_octets(self):
        serveur = web.creer(domaine.Assistant(self.modele, adaptateurs.DepotMemoire()), souvenirs=self.souvenirs)
        threading.Thread(target=serveur.serve_forever, daemon=True).start()
        self.addCleanup(serveur.server_close)
        self.addCleanup(serveur.shutdown)

        def demander(methode, corps=None):
            liaison = http.client.HTTPConnection("127.0.0.1", serveur.server_port, timeout=10)
            liaison.request(methode, "/v1/souvenirs", corps and json.dumps(corps).encode())
            reponse = liaison.getresponse()
            rendu = reponse.status, json.loads(reponse.read())
            liaison.close()
            return rendu

        self.assertEqual(demander("POST", {"sujet": "ville", "valeur": "ORNITHORYNQUE"})[0], 201)
        for mauvais in ({"sujet": "ville"}, {"sujet": "", "valeur": "x"}, {"sujet": "x", "valeur": "y" * 201}, {"sujet": 1, "valeur": "x"}):
            self.assertEqual(demander("POST", mauvais)[0], 400, mauvais)
        self.assertEqual([f["valeur"] for f in demander("GET")[1]["souvenirs"]], ["ORNITHORYNQUE"])
        self.assertIn(b"ORNITHORYNQUE", self.fichier.read_bytes())
        self.assertEqual(demander("DELETE"), (200, {"effaces": 1}))
        self.assertNotIn(b"ORNITHORYNQUE", self.fichier.read_bytes())

    def test_sans_memoire_la_route_n_existe_pas(self):
        self.assertIsNone(web.Gestionnaire.souvenirs)


if __name__ == "__main__":
    unittest.main()

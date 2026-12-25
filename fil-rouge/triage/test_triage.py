import http.server
import json
import os
import pathlib
import sys
import threading
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import triage  # noqa: E402

LIGNE = "prod-ldap4 sshd: User carol not allowed because not listed in AllowUsers"


class Modele(http.server.BaseHTTPRequestHandler):
    reponse, recu = "", None

    def do_POST(self):
        type(self).recu = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        corps = json.dumps({"choices": [{"message": {"content": self.reponse}}]}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


class Triage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.serveur = http.server.HTTPServer(("127.0.0.1", 0), Modele)
        threading.Thread(target=cls.serveur.serve_forever, daemon=True).start()
        os.environ["LLM_BASE_URL"] = f"http://127.0.0.1:{cls.serveur.server_port}/v1"

    @classmethod
    def tearDownClass(cls):
        cls.serveur.shutdown()
        cls.serveur.server_close()

    def dire(self, reponse, ligne=LIGNE):
        Modele.reponse = reponse if isinstance(reponse, str) else json.dumps(reponse)
        return triage.trier(ligne)

    def test_une_fiche(self):
        r = self.dire({"code": "A1", "target": "carol", "urgency": "high"})
        self.assertEqual(r, {"ligne": LIGNE, "code": "A1", "cible": "carol", "urgence": "haute", "equipe": "securite"})
        self.assertEqual((Modele.recu["model"], Modele.recu["messages"][1]["content"]), ("triage", LIGNE))

    def test_l_urgence_ne_vient_pas_du_modele(self):
        self.assertEqual(self.dire({"code": "A1", "target": "carol", "urgency": "low"})["urgence"], "haute")

    def test_une_cible_inventee_part_chez_une_personne(self):
        for cible in ("charlene", "car", "", "prod-ldap4", "Carol"):
            self.assertEqual(self.dire({"code": "A1", "target": cible, "urgency": "high"}), {"ligne": LIGNE, "a_verifier": "cible absente de la ligne", "urgence": "haute"})

    def test_cibles_avec_de_la_ponctuation(self):
        for ligne, cible in (("test-a kernel: eth0: Link is Down", "eth0"), ("test-a df: /var/log is full", "/var/log"), ("test-a app: 10.0.4.12 timed out.", "10.0.4.12"), ("test-a apt: 'a.example.com'.", "a.example.com"), ("test-a systemd: Failed to start nginx.service", "nginx")):
            self.assertEqual(self.dire({"code": "R1", "target": cible}, ligne).get("cible"), cible)

    def test_le_reste_part_aussi_chez_une_personne(self):
        for reponse, raison in (("je ne sais pas", "illisible"), ("{oups}", "illisible"), ('{"code": "A1"}', "illisible"), ({"code": "Z9", "target": "carol"}, "code inconnu"), ({"code": "X0", "target": "-"}, "hors nomenclature")):
            self.assertEqual(self.dire(reponse)["a_verifier"], raison)

    def test_modele_eteint(self):
        ancien, os.environ["LLM_BASE_URL"] = os.environ["LLM_BASE_URL"], "http://127.0.0.1:1/v1"
        self.addCleanup(os.environ.__setitem__, "LLM_BASE_URL", ancien)
        self.assertEqual(triage.trier(LIGNE)["a_verifier"], "modèle injoignable")


if __name__ == "__main__":
    unittest.main()

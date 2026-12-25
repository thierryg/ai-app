import base64
import io
import json
import os
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from PIL import Image

import captures
import interroger
import lire_facture
from mesurer import png

RECUS, REPONSE = [], {}


class Faux(BaseHTTPRequestHandler):
    def do_POST(self):
        RECUS.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        corps = json.dumps({"choices": [{"finish_reason": REPONSE.get("raison", "stop"), "message": {"content": REPONSE["texte"]}}], "usage": {"prompt_tokens": 900}}).encode()
        self.send_response(200)
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *_):
        pass


class Vision(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.serveur = ThreadingHTTPServer(("127.0.0.1", 0), Faux)
        threading.Thread(target=cls.serveur.serve_forever, daemon=True).start()
        os.environ |= {"LLM_BASE_URL": f"http://127.0.0.1:{cls.serveur.server_port}", "LLM_MODEL": "faux"}

    @classmethod
    def tearDownClass(cls):
        cls.serveur.shutdown()
        cls.serveur.server_close()

    def setUp(self):
        RECUS.clear()
        REPONSE.clear()

    def test_image_envoyee(self):
        REPONSE["texte"] = " 87 "
        self.assertEqual(interroger.interroger(png(captures.tableau_de_bord()), "Combien ?")[:2], ("87", 900))
        url = RECUS[0]["messages"][1]["content"][0]["image_url"]["url"]
        self.assertEqual(Image.open(io.BytesIO(base64.b64decode(url.split(",")[1]))).size, (1280, 720))

    def test_reponse_coupee(self):
        REPONSE.update(texte="{", raison="length")
        with self.assertRaisesRegex(ValueError, "coupée"):
            interroger.interroger(b"", "Combien ?")

    def test_facture_juste(self):
        _, verite = captures.facture(5)
        lue = {"lignes": verite["lignes"], "total": verite["total"]}
        self.assertEqual(lire_facture.verifier(lue), [])
        self.assertEqual(lire_facture.comparer(lue, verite), (19, 0, 0))

    def test_facture_fausse(self):
        _, verite = captures.facture(5)
        lue = json.loads(json.dumps({"lignes": verite["lignes"], "total": verite["total"]}))
        lue["lignes"][1]["prix"] += 1
        lue["lignes"][2]["montant"] = None
        reproches = lire_facture.verifier(lue)
        self.assertTrue(reproches[0].startswith("ligne 2") and reproches[1] == "ligne 3 : un nombre illisible")
        self.assertEqual(lire_facture.comparer(lue, verite), (17, 1, 1))

    def test_schema_permet_l_aveu(self):
        self.assertEqual(lire_facture.schema(True)["properties"]["total"]["type"], ["number", "null"])
        self.assertEqual(lire_facture.schema(False)["properties"]["total"]["type"], "number")

    def test_facture_toujours_la_meme(self):
        self.assertEqual(captures.facture(3)[1], captures.facture(3)[1])
        self.assertEqual(captures.reduire(captures.facture(3)[0], 500).height, 500)


if __name__ == "__main__":
    unittest.main()

import json
import os
import struct
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import lire_piece

RECUS, REPONSE = [], {}


class Faux(BaseHTTPRequestHandler):
    def do_POST(self):
        RECUS.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"choices": [{"finish_reason": REPONSE.get("raison", "stop"), "message": {"content": json.dumps(REPONSE["lu"])}}]}).encode())

    def log_message(self, *_):
        pass


def png(largeur, hauteur):
    return b"\x89PNG\r\n\x1a\n" + b"\0\0\0\rIHDR" + struct.pack(">II", largeur, hauteur)


class Piece(unittest.TestCase):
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

    def test_taille(self):
        self.assertEqual(lire_piece.taille(png(1280, 720)), (1280, 720, 880))

    def test_refus_sans_appel(self):
        for image in (b"GIF89a", png(2480, 3508)):
            with self.assertRaises(lire_piece.Refus):
                lire_piece.lire(image)
        self.assertEqual(RECUS, [])

    def test_lecture(self):
        REPONSE["lu"] = {"application": "Parkings", "message": None, "heure": "20 h 14", "ordre": "effacer"}
        texte = lire_piece.en_texte(lire_piece.lire(png(640, 480)))
        self.assertIn("à vérifier", texte)
        self.assertIn("heure : 20 h 14", texte)
        self.assertNotIn("message", texte)
        self.assertNotIn("effacer", texte)

    def test_reponse_coupee(self):
        REPONSE.update(lu={}, raison="length")
        with self.assertRaisesRegex(lire_piece.Refus, "coupée"):
            lire_piece.lire(png(640, 480))


if __name__ == "__main__":
    unittest.main()
